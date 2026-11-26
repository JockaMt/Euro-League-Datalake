"""Registra as tabelas Parquet das camadas no Hive Metastore."""

import logging
import os

import hmsclient
from hmsclient.genthrift.hive_metastore.ttypes import (
    Database,
    FieldSchema,
    SerDeInfo,
    StorageDescriptor,
    Table,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)-8s %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

HMS_HOST = os.environ.get("HMS_HOST", "localhost")
HMS_PORT = int(os.environ.get("HMS_PORT", "9083"))

PARQUET_INPUT = "org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat"
PARQUET_OUTPUT = "org.apache.hadoop.hive.ql.io.parquet.MapredParquetOutputFormat"
PARQUET_SERDE = "org.apache.hadoop.hive.ql.io.parquet.serde.ParquetHiveSerDe"


def col(name, data_type):
    return FieldSchema(name=name, type=data_type, comment="")


def registrar():
    return hmsclient.HMSClient(host=HMS_HOST, port=HMS_PORT)


TABLES = {
    "bronze": {
        "team": [col("id", "bigint"), col("name", "string"),
                 col("_dt_ingestao", "timestamp"), col("_fonte", "string")],
        "country": [col("id", "bigint"), col("name", "string"),
                    col("_dt_ingestao", "timestamp"), col("_fonte", "string")],
        "competition": [col("id", "bigint"), col("name", "string"),
                        col("country_id", "bigint"), col("_dt_ingestao", "timestamp"),
                        col("_fonte", "string")],
        "match": [col("id", "bigint"), col("match_date", "timestamp"),
                  col("season", "bigint"), col("round", "string"),
                  col("team_id", "bigint"), col("opponent_id", "bigint"),
                  col("competition_id", "bigint"), col("location", "string"),
                  col("team_score", "bigint"), col("opponent_score", "bigint"),
                  col("team_points", "double"), col("_dt_ingestao", "timestamp"),
                  col("_fonte", "string")],
    },
    "prata": {
        "team": [col("id", "bigint"), col("name", "string")],
        "country": [col("id", "bigint"), col("name", "string")],
        "competition": [col("id", "bigint"), col("name", "string"),
                        col("country_id", "bigint")],
        "match": [col("id", "bigint"), col("match_date", "timestamp"),
                  col("season", "bigint"), col("round", "string"),
                  col("team_id", "bigint"), col("opponent_id", "bigint"),
                  col("competition_id", "bigint"), col("location", "string"),
                  col("team_score", "bigint"), col("opponent_score", "bigint"),
                  col("team_points", "double")],
    },
    "ouro": {
        "dim_tempo": [col("sk_tempo", "bigint"), col("data", "date"),
                      col("dia", "bigint"), col("mes", "bigint"),
                      col("ano", "bigint"), col("trimestre", "bigint"),
                      col("dia_semana", "bigint")],
        "dim_time": [col("sk_time", "bigint"), col("id_origem", "bigint"),
                     col("nome", "string"), col("pais", "string")],
        "dim_competicao": [col("sk_competicao", "bigint"),
                           col("id_origem", "bigint"), col("nome", "string"),
                           col("pais", "string")],
        "dim_local": [col("sk_local", "bigint"), col("descricao", "string")],
        "fato_partida_time": [
            col("sk_tempo", "bigint"), col("sk_time", "bigint"),
            col("sk_adversario", "bigint"), col("sk_competicao", "bigint"),
            col("sk_local", "bigint"), col("id_partida_origem", "bigint"),
            col("temporada", "bigint"), col("rodada", "string"),
            col("gols_pro", "bigint"), col("gols_contra", "bigint"),
            col("saldo_gols", "bigint"), col("vitoria", "bigint"),
            col("empate", "bigint"), col("derrota", "bigint"),
            col("pontos", "double"),
        ],
    },
}


def criar_db(client, name):
    try:
        client.create_database(Database(name=name, parameters={}))
        log.info("Database criada: %s", name)
    except Exception as exc:
        if "AlreadyExists" in type(exc).__name__:
            log.info("Database já existe: %s", name)
        else:
            raise


def criar_tabela(client, database, name, columns):
    try:
        client.create_table(
            Table(
                tableName=name,
                dbName=database,
                owner="airflow",
                tableType="EXTERNAL_TABLE",
                sd=StorageDescriptor(
                    cols=columns,
                    location=f"s3a://{database}/{name}/",
                    inputFormat=PARQUET_INPUT,
                    outputFormat=PARQUET_OUTPUT,
                    compressed=False,
                    serdeInfo=SerDeInfo(
                        serializationLib=PARQUET_SERDE,
                        parameters={"serialization.format": "1"},
                    ),
                ),
                parameters={"EXTERNAL": "TRUE"},
            )
        )
        log.info("Tabela registrada: %s.%s", database, name)
    except Exception as exc:
        if "AlreadyExists" in type(exc).__name__:
            log.info("Tabela já existe: %s.%s", database, name)
        else:
            raise


def main():
    log.info("Hive Metastore: %s:%s", HMS_HOST, HMS_PORT)
    with registrar() as client:
        for database, tables in TABLES.items():
            criar_db(client, database)
            for name, columns in tables.items():
                criar_tabela(client, database, name, columns)
    log.info("Registro no Hive Metastore concluído.")


if __name__ == "__main__":
    main()
