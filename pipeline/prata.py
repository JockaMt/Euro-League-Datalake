"""Camada Prata: limpeza e tipagem das tabelas de partidas."""

import io
import logging
from datetime import date

import boto3
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from botocore.config import Config

from config import (
    BUCKET_BRONZE,
    BUCKET_PRATA,
    MINIO_ACCESS_KEY,
    MINIO_ENDPOINT,
    MINIO_SECRET_KEY,
    TABELAS_FONTE,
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


def ler_bronze(s3, tabela: str, dt_ingestao: str) -> pd.DataFrame:
    key = f"{tabela}/dt_ingestao={dt_ingestao}/{tabela}.parquet"
    response = s3.get_object(Bucket=BUCKET_BRONZE, Key=key)
    return pd.read_parquet(io.BytesIO(response["Body"].read()))


def gravar_prata(s3, df: pd.DataFrame, tabela: str, dt_ingestao: str) -> int:
    key = f"{tabela}/dt_ingestao={dt_ingestao}/{tabela}.parquet"
    table = pa.Table.from_pandas(df, preserve_index=False)
    buffer = io.BytesIO()
    pq.write_table(table, buffer, compression="snappy")
    buffer.seek(0)
    s3.put_object(Bucket=BUCKET_PRATA, Key=key, Body=buffer.getvalue())
    return len(df)


def transformar_team(df: pd.DataFrame) -> pd.DataFrame:
    result = df[["id", "name"]].copy()
    result["name"] = result["name"].astype("string").str.strip()
    result = result.dropna(subset=["id", "name"])
    result = result[result["name"] != ""].drop_duplicates(subset=["id"])
    result["id"] = pd.to_numeric(result["id"], errors="raise").astype("int64")
    return result.reset_index(drop=True)


def transformar_country(df: pd.DataFrame) -> pd.DataFrame:
    result = df[["id", "name"]].copy()
    result["name"] = result["name"].astype("string").str.strip()
    result = result.dropna(subset=["id", "name"])
    result = result[result["name"] != ""].drop_duplicates(subset=["id"])
    result["id"] = pd.to_numeric(result["id"], errors="raise").astype("int64")
    return result.reset_index(drop=True)


def transformar_competition(df: pd.DataFrame) -> pd.DataFrame:
    result = df[["id", "name", "country_id"]].copy()
    result["name"] = result["name"].astype("string").str.strip()
    result = result.dropna(subset=["id", "name"])
    result = result[result["name"] != ""].drop_duplicates(subset=["id"])
    result["id"] = pd.to_numeric(result["id"], errors="raise").astype("int64")
    result["country_id"] = pd.to_numeric(result["country_id"], errors="coerce").astype("Int64")
    return result.reset_index(drop=True)


def transformar_match(df: pd.DataFrame) -> pd.DataFrame:
    columns = [
        "id", "match_date", "season", "round", "team_id", "opponent_id",
        "competition_id", "location", "team_score", "opponent_score",
        "team_points",
    ]
    result = df[columns].copy()
    result["match_date"] = pd.to_datetime(result["match_date"], errors="coerce")
    result["round"] = result["round"].astype("string").str.strip()
    result["location"] = result["location"].astype("string").str.strip()
    result["season"] = pd.to_numeric(result["season"], errors="coerce").astype("Int64")
    for column in (
        "id", "team_id", "opponent_id", "competition_id", "team_score",
        "opponent_score",
    ):
        result[column] = pd.to_numeric(result[column], errors="coerce").astype("Int64")
    result["team_points"] = pd.to_numeric(result["team_points"], errors="coerce")
    result = result.dropna(
        subset=["id", "match_date", "team_id", "opponent_id", "team_score", "opponent_score"]
    )
    return result.reset_index(drop=True)


TRANSFORMATIONS = {
    "team": transformar_team,
    "country": transformar_country,
    "competition": transformar_competition,
    "match": transformar_match,
}


def executar_prata(dt_ingestao: str = None) -> list[dict]:
    if dt_ingestao is None:
        dt_ingestao = date.today().isoformat()

    s3 = get_s3()
    metrics = []
    for table_name in TABELAS_FONTE:
        try:
            raw = ler_bronze(s3, table_name, dt_ingestao)
            clean = TRANSFORMATIONS[table_name](raw)
            rows = gravar_prata(s3, clean, table_name, dt_ingestao)
            metrics.append({"tabela": table_name, "linhas": rows, "status": "ok"})
            log.info("Prata: %s (%s linhas)", table_name, rows)
        except Exception as exc:
            log.exception("Erro ao transformar %s na Prata", table_name)
            metrics.append(
                {"tabela": table_name, "linhas": 0, "status": "erro", "erro": str(exc)}
            )
    return metrics
