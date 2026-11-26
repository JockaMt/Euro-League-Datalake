"""
run.py — Orquestrador do pipeline de dados
==========================================
Executa as três camadas em sequência:
    1. Bronze → ingestão raw do Postgres
    2. Prata  → limpeza e normalização
    3. Ouro   → star schema dimensional

Uso:
    python pipeline/run.py
    python pipeline/run.py --camada bronze
    python pipeline/run.py --data 2024-12-01
"""

import argparse
import logging
import sys
import time
from datetime import date

# Adiciona o diretório pai ao path para importar os módulos
sys.path.insert(0, "pipeline")

from bronze import executar_bronze
from prata  import executar_prata
from ouro   import executar_ouro

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)-8s %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)


def imprimir_resumo(metricas: list[dict], camada: str, elapsed: float):
    ok    = sum(1 for m in metricas if m["status"] == "ok")
    total = sum(m["linhas"] for m in metricas)
    erros = [m for m in metricas if m["status"] != "ok"]

    log.info(f"\n{'─'*50}")
    log.info(f"  {camada.upper()} concluído em {elapsed:.1f}s")
    log.info(f"  Tabelas OK:  {ok}/{len(metricas)}")
    log.info(f"  Linhas:      {total:,}")
    if erros:
        for e in erros:
            log.warning(f"  ⚠ {e['tabela']}: {e.get('erro', e['status'])}")
    log.info(f"{'─'*50}\n")


def executar_pipeline(camada: str = "todas", dt_ingestao: str = None):
    if dt_ingestao is None:
        dt_ingestao = date.today().isoformat()

    log.info("╔══════════════════════════════════════════════════════╗")
    log.info("║   Pipeline Vendas Lakehouse                          ║")
    log.info(f"║   Data de ingestão: {dt_ingestao:<33}║")
    log.info("╚══════════════════════════════════════════════════════╝\n")

    inicio_total = time.time()

    if camada in ("todas", "bronze"):
        t = time.time()
        m = executar_bronze(dt_ingestao)
        imprimir_resumo(m, "bronze", time.time() - t)

    if camada in ("todas", "prata"):
        t = time.time()
        m = executar_prata(dt_ingestao)
        imprimir_resumo(m, "prata", time.time() - t)

    if camada in ("todas", "ouro"):
        t = time.time()
        m = executar_ouro(dt_ingestao)
        imprimir_resumo(m, "ouro", time.time() - t)

    total = time.time() - inicio_total
    log.info(f"✓ Pipeline concluído em {total:.1f}s")
    log.info(f"\nPróximos passos:")
    log.info(f"  1. Registrar tabelas no Trino:")
    log.info(f"     docker exec -i trino trino < sql/registrar_tabelas_trino.sql")
    log.info(f"  2. Abrir Trino Web UI:  http://localhost:8080")
    log.info(f"  3. Abrir Superset:      http://localhost:8088  (admin/admin)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Pipeline Vendas Lakehouse")
    parser.add_argument(
        "--camada",
        choices=["todas", "bronze", "prata", "ouro"],
        default="todas",
        help="Camada a executar (default: todas)",
    )
    parser.add_argument(
        "--data",
        default=date.today().isoformat(),
        help="Data de ingestão YYYY-MM-DD (default: hoje)",
    )
    args = parser.parse_args()
    executar_pipeline(args.camada, args.data)
