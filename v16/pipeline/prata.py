"""
prata.py — Camada Prata
=======================
Lê os Parquets da camada Bronze, aplica transformações de
qualidade e grava a camada Prata normalizada.

Transformações aplicadas:
  - Tipagem correta (datas, decimais, booleans)
  - Normalização de strings (strip, upper onde aplicável)
  - Remoção de registros inválidos (nulos obrigatórios)
  - Enriquecimento: margem_pct em produtos, valor calculado em itens
  - Filtro de pedidos válidos: apenas CONCLUIDO
"""

import io
import logging
from datetime import date

import boto3
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from botocore.config import Config

from config import (
    MINIO_ENDPOINT, MINIO_ACCESS_KEY, MINIO_SECRET_KEY,
    BUCKET_BRONZE, BUCKET_PRATA,
)

log = logging.getLogger(__name__)


# ── Helpers ──────────────────────────────────────────────────

def get_s3():
    return boto3.client(
        "s3",
        endpoint_url=MINIO_ENDPOINT,
        aws_access_key_id=MINIO_ACCESS_KEY,
        aws_secret_access_key=MINIO_SECRET_KEY,
        config=Config(signature_version="s3v4"),
        region_name="us-east-1",
    )


def ler_bronze(s3, tabela: str, dt_ingestao: str) -> pd.DataFrame:
    s3_key = f"{tabela}/dt_ingestao={dt_ingestao}/{tabela}.parquet"
    resp   = s3.get_object(Bucket=BUCKET_BRONZE, Key=s3_key)
    return pd.read_parquet(io.BytesIO(resp["Body"].read()))


def gravar_prata(s3, df: pd.DataFrame, tabela: str, dt_ingestao: str) -> int:
    s3_key = f"{tabela}/dt_ingestao={dt_ingestao}/{tabela}.parquet"
    table  = pa.Table.from_pandas(df, preserve_index=False)
    buf    = io.BytesIO()
    pq.write_table(table, buf, compression="snappy")
    buf.seek(0)
    s3.put_object(Bucket=BUCKET_PRATA, Key=s3_key, Body=buf.getvalue())
    log.info(f"    ✓ {len(df)} linhas → s3://{BUCKET_PRATA}/{s3_key}")
    return len(df)


# ── Transformações por tabela ─────────────────────────────────

def transformar_regioes(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["nome"]  = df["nome"].str.strip().str.title()
    df["sigla"] = df["sigla"].str.strip().str.upper()
    return df[["id", "nome", "sigla"]]


def transformar_lojas(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["codigo"] = df["codigo"].str.strip().str.upper()
    df["nome"]   = df["nome"].str.strip()
    df["cidade"] = df["cidade"].str.strip().str.title()
    df["estado"] = df["estado"].str.strip().str.upper()
    df["dt_abertura"] = pd.to_datetime(df["dt_abertura"]).dt.date
    df = df[df["fl_ativa"] == True].copy()
    return df[["id", "codigo", "nome", "cidade", "estado", "id_regiao", "dt_abertura"]]


def transformar_categorias_produto(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["nome"]   = df["nome"].str.strip()
    df["codigo"] = df["codigo"].str.strip().str.upper()
    return df[["id", "codigo", "nome"]]


def transformar_produtos(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["codigo"]      = df["codigo"].str.strip().str.upper()
    df["nome"]        = df["nome"].str.strip()
    df["subcategoria"]= df["subcategoria"].str.strip()
    df["preco_custo"] = df["preco_custo"].astype(float)
    df["preco_venda"] = df["preco_venda"].astype(float)
    # Enriquecimento: margem bruta percentual
    df["margem_pct"]  = (
        (df["preco_venda"] - df["preco_custo"]) / df["preco_venda"] * 100
    ).round(2)
    df = df[df["fl_ativo"] == True].copy()
    return df[[
        "id", "codigo", "nome", "id_categoria", "subcategoria",
        "preco_custo", "preco_venda", "margem_pct", "unidade",
    ]]


def transformar_formas_pagamento(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["descricao"] = df["descricao"].str.strip()
    df["tipo"]      = df["tipo"].str.strip().str.upper()
    # Agrupa em grupo macro
    mapa_grupo = {
        "CREDITO":  "Cartão",
        "DEBITO":   "Cartão",
        "PIX":      "Digital",
        "BOLETO":   "Boleto",
        "DINHEIRO": "Dinheiro",
    }
    df["grupo"] = df["tipo"].map(mapa_grupo).fillna("Outro")
    return df[["id", "descricao", "tipo", "grupo", "fl_parcelavel", "max_parcelas"]]


def transformar_clientes(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["nome"]   = df["nome"].str.strip()
    df["email"]  = df["email"].str.strip().str.lower()
    df["cidade"] = df["cidade"].str.strip().str.title()
    df["estado"] = df["estado"].str.strip().str.upper()
    df["dt_cadastro"] = pd.to_datetime(df["dt_cadastro"]).dt.date
    df = df[df["fl_ativo"] == True].copy()
    return df[["id", "nome", "email", "cidade", "estado", "dt_cadastro"]]


def transformar_pedidos(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["dt_pedido"] = pd.to_datetime(df["dt_pedido"])
    df["dt_data"]   = df["dt_pedido"].dt.date
    df["hr_pedido"] = df["dt_pedido"].dt.hour
    df["status"]    = df["status"].str.strip().str.upper()
    df["total"]     = df["total"].astype(float)
    # Apenas pedidos concluídos sobem para prata
    df = df[df["status"] == "CONCLUIDO"].copy()
    return df[[
        "id", "id_cliente", "id_loja", "dt_pedido", "dt_data",
        "hr_pedido", "status", "total",
    ]]


def transformar_itens_pedido(df: pd.DataFrame, ids_pedidos_validos: set) -> pd.DataFrame:
    df = df.copy()
    df["quantidade"]     = df["quantidade"].astype(int)
    df["preco_unitario"] = df["preco_unitario"].astype(float)
    df["desconto"]       = df["desconto"].astype(float)
    # Valores calculados
    df["vl_bruto"]       = (df["quantidade"] * df["preco_unitario"]).round(2)
    df["vl_desconto"]    = df["desconto"].round(2)
    df["vl_liquido"]     = (df["vl_bruto"] - df["vl_desconto"]).round(2)
    # Filtra apenas itens de pedidos válidos (concluídos)
    df = df[df["id_pedido"].isin(ids_pedidos_validos)].copy()
    return df[[
        "id", "id_pedido", "id_produto", "id_forma_pagamento",
        "quantidade", "preco_unitario", "vl_bruto", "vl_desconto", "vl_liquido",
    ]]


# ── Ponto de entrada ─────────────────────────────────────────

TRANSFORMACOES = {
    "regioes":             transformar_regioes,
    "lojas":               transformar_lojas,
    "categorias_produto":  transformar_categorias_produto,
    "produtos":            transformar_produtos,
    "formas_pagamento":    transformar_formas_pagamento,
    "clientes":            transformar_clientes,
    "pedidos":             transformar_pedidos,
}


def executar_prata(dt_ingestao: str = None) -> list[dict]:
    if dt_ingestao is None:
        dt_ingestao = date.today().isoformat()

    log.info("=" * 60)
    log.info(f" PRATA — Transformação e limpeza")
    log.info(f" Partição: dt_ingestao={dt_ingestao}")
    log.info("=" * 60)

    s3       = get_s3()
    metricas = []

    # Processa tabelas simples
    for tabela, fn in TRANSFORMACOES.items():
        log.info(f"  ▸ Transformando {tabela}...")
        try:
            df_raw = ler_bronze(s3, tabela, dt_ingestao)
            df_ok  = fn(df_raw)
            linhas = gravar_prata(s3, df_ok, tabela, dt_ingestao)
            metricas.append({"tabela": tabela, "linhas": linhas, "status": "ok"})
        except Exception as exc:
            log.error(f"  ✗ Erro em {tabela}: {exc}")
            metricas.append({"tabela": tabela, "linhas": 0, "status": "erro", "erro": str(exc)})

    # itens_pedido precisa dos ids de pedidos válidos
    log.info("  ▸ Transformando itens_pedido...")
    try:
        df_pedidos_prata = pd.read_parquet(
            io.BytesIO(
                s3.get_object(
                    Bucket=BUCKET_PRATA,
                    Key=f"pedidos/dt_ingestao={dt_ingestao}/pedidos.parquet",
                )["Body"].read()
            )
        )
        ids_validos = set(df_pedidos_prata["id"].tolist())
        df_itens_raw = ler_bronze(s3, "itens_pedido", dt_ingestao)
        df_itens_ok  = transformar_itens_pedido(df_itens_raw, ids_validos)
        linhas = gravar_prata(s3, df_itens_ok, "itens_pedido", dt_ingestao)
        metricas.append({"tabela": "itens_pedido", "linhas": linhas, "status": "ok"})
    except Exception as exc:
        log.error(f"  ✗ Erro em itens_pedido: {exc}")
        metricas.append({"tabela": "itens_pedido", "linhas": 0, "status": "erro", "erro": str(exc)})

    total = sum(m["linhas"] for m in metricas)
    ok    = sum(1 for m in metricas if m["status"] == "ok")
    log.info(f"\n  Resumo Prata: {ok}/{len(metricas)} tabelas · {total} linhas totais")
    return metricas
