"""Camada Ouro: dimensões e fato de partidas no esquema estrela."""

import io
import logging
from datetime import date

import boto3
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from botocore.config import Config

from config import (
    BUCKET_OURO,
    BUCKET_PRATA,
    MINIO_ACCESS_KEY,
    MINIO_ENDPOINT,
    MINIO_SECRET_KEY,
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


def ler_prata(s3, tabela: str, dt_ingestao: str) -> pd.DataFrame:
    key = f"{tabela}/dt_ingestao={dt_ingestao}/{tabela}.parquet"
    response = s3.get_object(Bucket=BUCKET_PRATA, Key=key)
    return pd.read_parquet(io.BytesIO(response["Body"].read()))


def gravar_ouro(s3, df: pd.DataFrame, tabela: str) -> int:
    key = f"{tabela}/{tabela}.parquet"
    table = pa.Table.from_pandas(df, preserve_index=False)
    buffer = io.BytesIO()
    pq.write_table(table, buffer, compression="snappy")
    buffer.seek(0)
    s3.put_object(Bucket=BUCKET_OURO, Key=key, Body=buffer.getvalue())
    return len(df)


def construir_dim_tempo(partidas: pd.DataFrame) -> pd.DataFrame:
    datas = pd.to_datetime(partidas["match_date"]).dt.date.dropna().drop_duplicates()
    rows = []
    for data in sorted(datas):
        rows.append(
            {
                "sk_tempo": int(data.strftime("%Y%m%d")),
                "data": data,
                "dia": data.day,
                "mes": data.month,
                "ano": data.year,
                "trimestre": (data.month - 1) // 3 + 1,
                "dia_semana": data.weekday(),
            }
        )
    return pd.DataFrame(
        rows,
        columns=[
            "sk_tempo", "data", "dia", "mes", "ano", "trimestre", "dia_semana",
        ],
    )


def construir_dim_time(times: pd.DataFrame) -> pd.DataFrame:
    times = times.sort_values("id").reset_index(drop=True)
    return pd.DataFrame(
        {
            "sk_time": range(1, len(times) + 1),
            "id_origem": times["id"].astype("int64"),
            "nome": times["name"],
            "pais": pd.Series([None] * len(times), dtype="string"),
        }
    )


def construir_dim_competicao(
    competicoes: pd.DataFrame, paises: pd.DataFrame
) -> pd.DataFrame:
    competicoes = competicoes.copy()
    competicoes["country_id"] = pd.to_numeric(
        competicoes["country_id"], errors="coerce"
    ).astype("Int64")
    paises = paises.rename(columns={"id": "country_id", "name": "pais"}).copy()
    paises["country_id"] = pd.to_numeric(
        paises["country_id"], errors="raise"
    ).astype("Int64")
    merged = competicoes.merge(
        paises,
        on="country_id",
        how="left",
    ).sort_values("id").reset_index(drop=True)
    merged["pais"] = merged["pais"].astype("string")
    return pd.DataFrame(
        {
            "sk_competicao": range(1, len(merged) + 1),
            "id_origem": merged["id"].astype("int64"),
            "nome": merged["name"],
            "pais": merged["pais"],
        }
    )


def construir_dim_local(partidas: pd.DataFrame) -> pd.DataFrame:
    locations = sorted(
        value for value in partidas["location"].dropna().unique() if str(value).strip()
    )
    return pd.DataFrame(
        {
            "sk_local": range(1, len(locations) + 1),
            "descricao": locations,
        }
    )


def construir_fato_partida_time(
    partidas: pd.DataFrame,
    dim_tempo: pd.DataFrame,
    dim_time: pd.DataFrame,
    dim_competicao: pd.DataFrame,
    dim_local: pd.DataFrame,
) -> pd.DataFrame:
    team_key_lookup = dict(zip(dim_time["id_origem"], dim_time["sk_time"]))
    competition_key_lookup = dict(
        zip(dim_competicao["id_origem"], dim_competicao["sk_competicao"])
    )
    valid_time_keys = set(dim_time["sk_time"].astype("int64"))
    valid_times = set(dim_tempo["sk_tempo"].astype("int64"))
    valid_locations = dict(zip(dim_local["descricao"], dim_local["sk_local"]))

    df = partidas.copy()
    df["sk_tempo"] = pd.to_datetime(df["match_date"]).dt.strftime("%Y%m%d").astype("int64")
    df["sk_time"] = df["team_id"].map(team_key_lookup).astype("Int64")
    df["sk_adversario"] = df["opponent_id"].map(team_key_lookup).astype("Int64")
    df["sk_competicao"] = pd.to_numeric(
        df["competition_id"], errors="coerce"
    ).map(competition_key_lookup).astype("Int64")
    df["sk_local"] = df["location"].map(valid_locations).astype("Int64")
    df["saldo_gols"] = df["team_score"] - df["opponent_score"]
    df["vitoria"] = (df["saldo_gols"] > 0).astype("int64")
    df["empate"] = (df["saldo_gols"] == 0).astype("int64")
    df["derrota"] = (df["saldo_gols"] < 0).astype("int64")
    df["pontos"] = pd.to_numeric(df["team_points"], errors="coerce")

    df = df[
        df["sk_tempo"].isin(valid_times)
        & df["sk_time"].isin(valid_time_keys)
        & df["sk_adversario"].isin(valid_time_keys)
    ]
    return pd.DataFrame(
        {
            "sk_tempo": df["sk_tempo"],
            "sk_time": df["sk_time"],
            "sk_adversario": df["sk_adversario"],
            "sk_competicao": df["sk_competicao"],
            "sk_local": df["sk_local"],
            "id_partida_origem": df["id"].astype("int64"),
            "temporada": df["season"].astype("Int64"),
            "rodada": df["round"],
            "gols_pro": df["team_score"].astype("int64"),
            "gols_contra": df["opponent_score"].astype("int64"),
            "saldo_gols": df["saldo_gols"].astype("int64"),
            "vitoria": df["vitoria"],
            "empate": df["empate"],
            "derrota": df["derrota"],
            "pontos": df["pontos"],
        }
    ).reset_index(drop=True)


def executar_ouro(dt_ingestao: str = None) -> list[dict]:
    if dt_ingestao is None:
        dt_ingestao = date.today().isoformat()

    s3 = get_s3()
    tables = {
        "team": ler_prata(s3, "team", dt_ingestao),
        "country": ler_prata(s3, "country", dt_ingestao),
        "competition": ler_prata(s3, "competition", dt_ingestao),
        "match": ler_prata(s3, "match", dt_ingestao),
    }

    dimensions = {
        "dim_tempo": construir_dim_tempo(tables["match"]),
        "dim_time": construir_dim_time(tables["team"]),
        "dim_competicao": construir_dim_competicao(
            tables["competition"], tables["country"]
        ),
        "dim_local": construir_dim_local(tables["match"]),
    }
    fact = construir_fato_partida_time(
        tables["match"],
        dimensions["dim_tempo"],
        dimensions["dim_time"],
        dimensions["dim_competicao"],
        dimensions["dim_local"],
    )

    metrics = []
    for name, frame in dimensions.items():
        rows = gravar_ouro(s3, frame, name)
        metrics.append({"tabela": name, "linhas": rows, "status": "ok"})
    rows = gravar_ouro(s3, fact, "fato_partida_time")
    metrics.append({"tabela": "fato_partida_time", "linhas": rows, "status": "ok"})
    log.info("Ouro: %s linhas na fato_partida_time", rows)
    return metrics
