"""
config.py — Configurações centrais do pipeline
Lê de variáveis de ambiente com fallback para valores locais.

Execução local (terminal):    usa defaults (localhost, porta 5433)
Execução via Airflow/Docker:  docker-compose injeta as variáveis
"""
import os

# ── PostgreSQL fonte ─────────────────────────────────────────
POSTGRES_HOST     = os.environ.get("POSTGRES_HOST",     "localhost")
POSTGRES_PORT     = int(os.environ.get("POSTGRES_PORT", "5433"))
POSTGRES_DB       = os.environ.get("POSTGRES_DB",       "vendas_oltp")
POSTGRES_USER     = os.environ.get("POSTGRES_USER",     "vendas")
POSTGRES_PASSWORD = os.environ.get("POSTGRES_PASSWORD", "vendas123")

POSTGRES_URI = (
    f"postgresql://{POSTGRES_USER}:{POSTGRES_PASSWORD}"
    f"@{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"
)

# ── MinIO ────────────────────────────────────────────────────
MINIO_ENDPOINT   = os.environ.get("MINIO_ENDPOINT",   "http://localhost:9000")
MINIO_ACCESS_KEY = os.environ.get("MINIO_ACCESS_KEY", "minioadmin")
MINIO_SECRET_KEY = os.environ.get("MINIO_SECRET_KEY", "minioadmin123")

BUCKET_BRONZE = "bronze"
BUCKET_PRATA  = "prata"
BUCKET_OURO   = "ouro"

# ── Hive Metastore ───────────────────────────────────────────
HMS_HOST = os.environ.get("HMS_HOST", "localhost")
HMS_PORT = int(os.environ.get("HMS_PORT", "9083"))

# ── Tabelas ──────────────────────────────────────────────────
TABELAS_FONTE = [
    "regioes", "lojas", "categorias_produto", "produtos",
    "formas_pagamento", "clientes", "pedidos", "itens_pedido",
]
