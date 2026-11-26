"""
pipeline_partidas.py — DAG do Airflow
=====================================
Orquestra o pipeline completo Bronze → Prata → Ouro → HMS.

Fluxo:
    ingestao_bronze
          ↓
    transformacao_prata
          ↓
    modelagem_ouro
          ↓
    registrar_metastore

Agendamento: diário (@daily)
  - Cada execução processa a partição do dia (ds = data de execução)
  - Pode ser executado manualmente via UI: Trigger DAG

Como acionar:
    1. Abrir http://localhost:8082
    2. Login: admin / admin
    3. Ativar a DAG "pipeline_partidas" (toggle)
    4. Clicar em "Trigger DAG" para execução imediata
"""

import sys
import logging
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator

# Adiciona /opt/airflow/pipeline ao path para importar os módulos
sys.path.insert(0, "/opt/airflow/pipeline")

log = logging.getLogger(__name__)

# ── Configurações default da DAG ─────────────────────────────
default_args = {
    "owner":           "engenharia-dados",
    "retries":         1,
    "retry_delay":     timedelta(minutes=5),
    "email_on_failure": False,
    "email_on_retry":   False,
}


# ── Funções chamadas por cada task ───────────────────────────

def task_bronze(ds: str, **kwargs):
    """Ingere as tabelas de partidas do PostgreSQL para a camada Bronze."""
    from bronze import executar_bronze
    log.info(f"Iniciando ingestão Bronze para data: {ds}")
    metricas = executar_bronze(dt_ingestao=ds)
    erros = [m for m in metricas if m["status"] != "ok"]
    if erros:
        raise ValueError(f"Bronze com erros: {erros}")
    total = sum(m["linhas"] for m in metricas)
    log.info(f"Bronze OK — {total} linhas ingeridas")
    return {"linhas": total, "tabelas": len(metricas)}


def task_prata(ds: str, **kwargs):
    """Transforma e limpa dados da Bronze para a camada Prata."""
    from prata import executar_prata
    log.info(f"Iniciando transformação Prata para data: {ds}")
    metricas = executar_prata(dt_ingestao=ds)
    erros = [m for m in metricas if m["status"] != "ok"]
    if erros:
        raise ValueError(f"Prata com erros: {erros}")
    total = sum(m["linhas"] for m in metricas)
    log.info(f"Prata OK — {total} linhas transformadas")
    return {"linhas": total}


def task_ouro(ds: str, **kwargs):
    """Constrói o star schema na camada Ouro."""
    from ouro import executar_ouro
    log.info(f"Iniciando modelagem Ouro para data: {ds}")
    metricas = executar_ouro(dt_ingestao=ds)
    erros = [m for m in metricas if m["status"] != "ok"]
    if erros:
        raise ValueError(f"Ouro com erros: {erros}")
    log.info("Ouro OK — star schema construído")
    return {"tabelas": len(metricas)}


def task_registrar_hms(**kwargs):
    """
    Registra (ou atualiza) as tabelas no Hive Metastore via Thrift.
    Idempotente: ignora tabelas que já existem.
    """
    from registrar_tabelas import main as registrar
    log.info("Registrando tabelas no Hive Metastore...")
    registrar()
    log.info("HMS OK — catálogo atualizado")


# ── Definição da DAG ─────────────────────────────────────────
with DAG(
    dag_id="pipeline_partidas",
    description="Pipeline Medallion de partidas: Bronze → Prata → Ouro → Hive Metastore",
    start_date=datetime(2025, 1, 1),
    schedule="@daily",
    catchup=False,
    default_args=default_args,
    tags=["partidas", "medallion", "lakehouse"],
    doc_md="""
## Pipeline de Partidas

Pipeline diário que processa partidas do banco `europa_league`
em três camadas (Medallion Architecture):

| Camada | O que faz |
|--------|-----------|
| Bronze | Cópia raw das tabelas `public.team`, `country`, `competition` e `match` |
| Prata  | Limpeza e tipagem dos dados |
| Ouro   | Esquema estrela com fato de partidas e dimensões |

Após a carga, registra as tabelas no Hive Metastore
para que o Trino e o Superset possam consultá-las.
    """,
) as dag:

    ingestao_bronze = PythonOperator(
        task_id="ingestao_bronze",
        python_callable=task_bronze,
        doc_md="Lê team, country, competition e match para Parquet no bucket bronze/",
    )

    transformacao_prata = PythonOperator(
        task_id="transformacao_prata",
        python_callable=task_prata,
        doc_md="Aplica limpeza, tipagem e filtros. Grava no bucket prata/",
    )

    modelagem_ouro = PythonOperator(
        task_id="modelagem_ouro",
        python_callable=task_ouro,
        doc_md="Constrói dimensões e fato_partida_time no bucket ouro/",
    )

    registrar_metastore = PythonOperator(
        task_id="registrar_metastore",
        python_callable=task_registrar_hms,
        doc_md="Registra/atualiza as tabelas no Hive Metastore via Thrift",
    )

    # Dependências em cadeia
    ingestao_bronze >> transformacao_prata >> modelagem_ouro >> registrar_metastore
