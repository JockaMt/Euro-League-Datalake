"""Configurações centrais do pipeline de partidas."""
import os
from urllib.parse import quote_plus

POSTGRES_HOST = os.environ.get("POSTGRES_HOST", "localhost")
POSTGRES_PORT = int(os.environ.get("POSTGRES_PORT", "5433"))
POSTGRES_DB = os.environ.get("POSTGRES_DB", "europa_league")
POSTGRES_USER = os.environ.get("POSTGRES_USER", "europa_user")
POSTGRES_PASSWORD = os.environ.get("POSTGRES_PASSWORD")
POSTGRES_SCHEMA = os.environ.get("POSTGRES_SCHEMA", "public")

if not POSTGRES_PASSWORD:
    raise RuntimeError("Defina POSTGRES_PASSWORD para conectar ao banco de origem.")

POSTGRES_URI = (
    f"postgresql://{quote_plus(POSTGRES_USER)}:{quote_plus(POSTGRES_PASSWORD)}"
    f"@{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"
)

MINIO_ENDPOINT = os.environ.get("MINIO_ENDPOINT", "http://localhost:9000")
MINIO_ACCESS_KEY = os.environ.get("MINIO_ACCESS_KEY", "minioadmin")
MINIO_SECRET_KEY = os.environ.get("MINIO_SECRET_KEY", "minioadmin123")

BUCKET_BRONZE = "bronze"
BUCKET_PRATA = "prata"
BUCKET_OURO = "ouro"

HMS_HOST = os.environ.get("HMS_HOST", "localhost")
HMS_PORT = int(os.environ.get("HMS_PORT", "9083"))

TABELAS_FONTE = ["team", "country", "competition", "match"]
