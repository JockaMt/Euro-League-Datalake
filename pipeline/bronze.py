"""
bronze.py — Camada Bronze
=========================
Lê todas as tabelas do PostgreSQL (OLTP) e grava como Parquet
no MinIO, sem nenhuma transformação.

Estratégia:
  - Full load: substitui o arquivo do dia a cada execução
  - Particionado por data de ingestão: bronze/{tabela}/dt_ingestao=YYYY-MM-DD/
  - Adiciona metadados: _dt_ingestao, _fonte
"""

import io
import logging
from datetime import date

import boto3
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import sqlalchemy
from botocore.config import Config

from config import (
    POSTGRES_URI, MINIO_ENDPOINT, MINIO_ACCESS_KEY, MINIO_SECRET_KEY,
    POSTGRES_SCHEMA, BUCKET_BRONZE, TABELAS_FONTE,
)

log = logging.getLogger(__name__)


def get_s3():
    return boto3.client(
        "s3",
        endpoint_url=MINIO_ENDPOINT,
        aws_access_key_id=MINIO_ACCESS_KEY,
        aws_secret_access_key=MINIO_SECRET_KEY,
        config=Config(signature_version="s3v4"),
        region_name="us-east-1",
    )


def get_engine():
    return sqlalchemy.create_engine(POSTGRES_URI)


def gravar_parquet_no_minio(s3, df: pd.DataFrame, bucket: str, s3_key: str) -> int:
    """Converte DataFrame para Parquet e envia ao MinIO."""
    table = pa.Table.from_pandas(df, preserve_index=False)
    buffer = io.BytesIO()
    pq.write_table(table, buffer, compression="snappy")
    buffer.seek(0)
    s3.put_object(
        Bucket=bucket,
        Key=s3_key,
        Body=buffer.getvalue(),
        ContentType="application/octet-stream",
    )
    return len(df)


def ingerir_tabela(engine, s3, tabela: str, dt_ingestao: str) -> dict:
    """
    Lê uma tabela inteira do Postgres e grava na camada Bronze.
    Compatível com SQLAlchemy 1.4.x (usado pelo Airflow 2.10.x).
    """
    log.info(f"  ▸ Lendo {tabela}...")

    # conn.connection retorna a conexão DBAPI nativa (tem .cursor())
    # Funciona com SQLAlchemy 1.4 e 2.x
    with engine.connect() as conn:
        raw_conn = conn.connection
        df = pd.read_sql(
            f'SELECT * FROM "{POSTGRES_SCHEMA}"."{tabela}"', raw_conn
        )

    if df.empty:
        log.warning(f"    Tabela {tabela} está vazia — pulando.")
        return {"tabela": tabela, "linhas": 0, "status": "vazio"}

    # Metadados de rastreabilidade
    df["_dt_ingestao"] = pd.Timestamp.utcnow()
    df["_fonte"] = f"postgres/{POSTGRES_SCHEMA}/{tabela}"

    s3_key = f"{tabela}/dt_ingestao={dt_ingestao}/{tabela}.parquet"
    linhas = gravar_parquet_no_minio(s3, df, BUCKET_BRONZE, s3_key)

    log.info(f"    ✓ {linhas} linhas → s3://{BUCKET_BRONZE}/{s3_key}")
    return {"tabela": tabela, "linhas": linhas, "status": "ok", "s3_key": s3_key}


def executar_bronze(dt_ingestao: str = None) -> list[dict]:
    """
    Ponto de entrada da camada Bronze.
    Ingere todas as tabelas listadas em TABELAS_FONTE.
    """
    if dt_ingestao is None:
        dt_ingestao = date.today().isoformat()

    log.info("=" * 60)
    log.info(f" BRONZE — Ingestão de {len(TABELAS_FONTE)} tabelas")
    log.info(f" Partição: dt_ingestao={dt_ingestao}")
    log.info("=" * 60)

    engine = get_engine()
    s3     = get_s3()
    metricas = []

    for tabela in TABELAS_FONTE:
        try:
            resultado = ingerir_tabela(engine, s3, tabela, dt_ingestao)
            metricas.append(resultado)
        except Exception as exc:
            log.error(f"  ✗ Erro em {tabela}: {exc}")
            metricas.append({"tabela": tabela, "linhas": 0, "status": "erro", "erro": str(exc)})

    total = sum(m["linhas"] for m in metricas)
    ok    = sum(1 for m in metricas if m["status"] == "ok")
    log.info(f"\n  Resumo Bronze: {ok}/{len(TABELAS_FONTE)} tabelas · {total} linhas totais")
    return metricas