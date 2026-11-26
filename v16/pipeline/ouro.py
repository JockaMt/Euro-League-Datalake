"""
ouro.py — Camada Ouro (Star Schema)
=====================================
Lê a camada Prata e constrói o modelo dimensional:

  Dimensões:
    dim_produto       — produto, categoria, subcategoria, margens
    dim_loja          — loja, cidade, estado, região
    dim_tipo_pagamento — forma de pagamento, tipo, grupo
    dim_tempo         — calendário a partir das datas dos pedidos

  Fato:
    fato_vendas       — granularidade: 1 linha por item de pedido

Modelo Star Schema:
                    dim_tempo
                        │
  dim_produto ──── fato_vendas ──── dim_loja
                        │
               dim_tipo_pagamento
"""

import io
import logging
from datetime import date, timedelta

import boto3
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from botocore.config import Config

from config import (
    MINIO_ENDPOINT, MINIO_ACCESS_KEY, MINIO_SECRET_KEY,
    BUCKET_PRATA, BUCKET_OURO,
)

log = logging.getLogger(__name__)

MESES_PT = {
    1: "Janeiro", 2: "Fevereiro",  3: "Março",    4: "Abril",
    5: "Maio",    6: "Junho",      7: "Julho",     8: "Agosto",
    9: "Setembro",10: "Outubro",   11: "Novembro", 12: "Dezembro",
}
DIAS_PT = {
    0: "Segunda", 1: "Terça",   2: "Quarta",
    3: "Quinta",  4: "Sexta",   5: "Sábado", 6: "Domingo",
}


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


def ler_prata(s3, tabela: str, dt_ingestao: str) -> pd.DataFrame:
    key  = f"{tabela}/dt_ingestao={dt_ingestao}/{tabela}.parquet"
    resp = s3.get_object(Bucket=BUCKET_PRATA, Key=key)
    return pd.read_parquet(io.BytesIO(resp["Body"].read()))


def gravar_ouro(s3, df: pd.DataFrame, tabela: str) -> int:
    """Grava na camada Ouro sem particionamento (full replace)."""
    key   = f"{tabela}/{tabela}.parquet"
    table = pa.Table.from_pandas(df, preserve_index=False)
    buf   = io.BytesIO()
    pq.write_table(table, buf, compression="snappy")
    buf.seek(0)
    s3.put_object(Bucket=BUCKET_OURO, Key=key, Body=buf.getvalue())
    log.info(f"    ✓ {len(df)} linhas → s3://{BUCKET_OURO}/{key}")
    return len(df)


# ── Dimensões ─────────────────────────────────────────────────

def construir_dim_produto(s3, dt_ingestao: str) -> pd.DataFrame:
    """
    Dimensão Produto
    Junta: produtos + categorias_produto
    """
    produtos    = ler_prata(s3, "produtos", dt_ingestao)
    categorias  = ler_prata(s3, "categorias_produto", dt_ingestao)

    df = produtos.merge(
        categorias[["id", "nome", "codigo"]].rename(columns={
            "id":     "id_categoria",
            "nome":   "nm_categoria",
            "codigo": "cd_categoria",
        }),
        on="id_categoria",
        how="left",
    )

    dim = pd.DataFrame({
        "sk_produto":      df["id"],
        "cd_produto":      df["codigo"],
        "nm_produto":      df["nome"],
        "cd_categoria":    df["cd_categoria"],
        "nm_categoria":    df["nm_categoria"],
        "ds_subcategoria": df["subcategoria"],
        "vl_preco_custo":  df["preco_custo"].round(2),
        "vl_preco_venda":  df["preco_venda"].round(2),
        "pct_margem":      df["margem_pct"].round(2),
        "ds_unidade":      df["unidade"],
    })
    return dim


def construir_dim_loja(s3, dt_ingestao: str) -> pd.DataFrame:
    """
    Dimensão Loja
    Junta: lojas + regioes
    """
    lojas   = ler_prata(s3, "lojas", dt_ingestao)
    regioes = ler_prata(s3, "regioes", dt_ingestao)

    df = lojas.merge(
        regioes[["id", "nome", "sigla"]].rename(columns={
            "id":    "id_regiao",
            "nome":  "nm_regiao",
            "sigla": "sg_regiao",
        }),
        on="id_regiao",
        how="left",
    )

    dim = pd.DataFrame({
        "sk_loja":      df["id"],
        "cd_loja":      df["codigo"],
        "nm_loja":      df["nome"],
        "nm_cidade":    df["cidade"],
        "sg_estado":    df["estado"],
        "nm_regiao":    df["nm_regiao"],
        "sg_regiao":    df["sg_regiao"],
        "dt_abertura":  df["dt_abertura"],
    })
    return dim


def construir_dim_tipo_pagamento(s3, dt_ingestao: str) -> pd.DataFrame:
    """
    Dimensão Tipo de Pagamento
    """
    df = ler_prata(s3, "formas_pagamento", dt_ingestao)

    dim = pd.DataFrame({
        "sk_tipo_pagamento": df["id"],
        "ds_pagamento":      df["descricao"],
        "tp_pagamento":      df["tipo"],
        "ds_grupo":          df["grupo"],
        "fl_parcelavel":     df["fl_parcelavel"],
        "nr_max_parcelas":   df["max_parcelas"],
    })
    return dim


def construir_dim_tempo(datas: pd.Series) -> pd.DataFrame:
    """
    Dimensão Tempo
    Gerada a partir das datas dos pedidos.
    SK: inteiro no formato YYYYMMDD
    """
    datas_unicas = pd.to_datetime(datas).dt.date
    data_min = datas_unicas.min()
    data_max = datas_unicas.max()

    # Gera todas as datas do período
    todas = pd.date_range(start=data_min, end=data_max, freq="D")

    registros = []
    for dt in todas:
        registros.append({
            "sk_data":       int(dt.strftime("%Y%m%d")),
            "dt_data":       dt.date(),
            "nr_ano":        dt.year,
            "nr_mes":        dt.month,
            "nr_dia":        dt.day,
            "nr_trimestre":  (dt.month - 1) // 3 + 1,
            "ds_trimestre":  f"T{(dt.month - 1) // 3 + 1}/{dt.year}",
            "nm_mes":        MESES_PT[dt.month],
            "ds_ano_mes":    dt.strftime("%Y-%m"),
            "nr_dia_semana": dt.weekday(),
            "ds_dia_semana": DIAS_PT[dt.weekday()],
            "fl_fim_semana": dt.weekday() >= 5,
        })

    return pd.DataFrame(registros)


# ── Fato Vendas ───────────────────────────────────────────────

def construir_fato_vendas(
    s3,
    dt_ingestao: str,
    dim_produto: pd.DataFrame,
    dim_loja: pd.DataFrame,
    dim_tipo_pagamento: pd.DataFrame,
    dim_tempo: pd.DataFrame,
) -> pd.DataFrame:
    """
    Fato Vendas — granularidade: 1 linha por item de pedido concluído.

    Métricas:
        vl_quantidade   → quantidade de itens
        vl_preco_unit   → preço unitário no momento da venda
        vl_bruto        → vl_quantidade * vl_preco_unit
        vl_desconto     → desconto aplicado
        vl_liquido      → vl_bruto - vl_desconto
        vl_custo        → vl_quantidade * vl_preco_custo (da dim_produto)
        vl_margem       → vl_liquido - vl_custo
        pct_margem_real → vl_margem / vl_liquido * 100
    """
    itens   = ler_prata(s3, "itens_pedido", dt_ingestao)
    pedidos = ler_prata(s3, "pedidos", dt_ingestao)

    # Junta itens com pedidos para obter loja e data
    df = itens.merge(
        pedidos[["id", "id_loja", "dt_data"]].rename(columns={"id": "id_pedido"}),
        on="id_pedido",
        how="left",
    )

    # SK data
    df["dt_data"] = pd.to_datetime(df["dt_data"]).dt.date
    df["sk_data"] = df["dt_data"].apply(lambda d: int(d.strftime("%Y%m%d")))

    # Lookup de custo do produto para calcular margem real
    custo_lookup = dim_produto.set_index("sk_produto")["vl_preco_custo"].to_dict()
    df["vl_custo"] = (
        df["id_produto"].map(custo_lookup) * df["quantidade"]
    ).round(2)

    fato = pd.DataFrame({
        "sk_data":           df["sk_data"],
        "sk_produto":        df["id_produto"],
        "sk_loja":           df["id_loja"],
        "sk_tipo_pagamento": df["id_forma_pagamento"],
        "cd_pedido":         df["id_pedido"],
        "cd_item":           df["id"],
        "vl_quantidade":     df["quantidade"],
        "vl_preco_unit":     df["preco_unitario"].round(2),
        "vl_bruto":          df["vl_bruto"].round(2),
        "vl_desconto":       df["vl_desconto"].round(2),
        "vl_liquido":        df["vl_liquido"].round(2),
        "vl_custo":          df["vl_custo"].round(2),
        "vl_margem":         (df["vl_liquido"] - df["vl_custo"]).round(2),
        "pct_margem_real":   (
            (df["vl_liquido"] - df["vl_custo"]) / df["vl_liquido"] * 100
        ).round(2),
    })

    return fato


# ── Ponto de entrada ─────────────────────────────────────────

def executar_ouro(dt_ingestao: str = None) -> list[dict]:
    if dt_ingestao is None:
        dt_ingestao = date.today().isoformat()

    log.info("=" * 60)
    log.info(f" OURO — Modelagem dimensional (Star Schema)")
    log.info("=" * 60)

    s3       = get_s3()
    metricas = []

    # ── Dimensões ────────────────────────────────────────────
    dimensoes = {
        "dim_produto":          construir_dim_produto,
        "dim_loja":             construir_dim_loja,
        "dim_tipo_pagamento":   construir_dim_tipo_pagamento,
    }

    dfs = {}
    for nome, fn in dimensoes.items():
        log.info(f"  ▸ Construindo {nome}...")
        try:
            df = fn(s3, dt_ingestao)
            gravar_ouro(s3, df, nome)
            dfs[nome] = df
            metricas.append({"tabela": nome, "linhas": len(df), "status": "ok"})
        except Exception as exc:
            log.error(f"  ✗ Erro em {nome}: {exc}")
            metricas.append({"tabela": nome, "linhas": 0, "status": "erro", "erro": str(exc)})
            dfs[nome] = pd.DataFrame()

    # ── Dimensão Tempo ───────────────────────────────────────
    log.info("  ▸ Construindo dim_tempo...")
    try:
        pedidos  = ler_prata(s3, "pedidos", dt_ingestao)
        dim_tempo = construir_dim_tempo(pedidos["dt_data"])
        gravar_ouro(s3, dim_tempo, "dim_tempo")
        dfs["dim_tempo"] = dim_tempo
        metricas.append({"tabela": "dim_tempo", "linhas": len(dim_tempo), "status": "ok"})
    except Exception as exc:
        log.error(f"  ✗ Erro em dim_tempo: {exc}")
        metricas.append({"tabela": "dim_tempo", "linhas": 0, "status": "erro", "erro": str(exc)})
        dfs["dim_tempo"] = pd.DataFrame()

    # ── Fato Vendas ──────────────────────────────────────────
    log.info("  ▸ Construindo fato_vendas...")
    try:
        fato = construir_fato_vendas(
            s3, dt_ingestao,
            dfs.get("dim_produto",         pd.DataFrame()),
            dfs.get("dim_loja",            pd.DataFrame()),
            dfs.get("dim_tipo_pagamento",  pd.DataFrame()),
            dfs.get("dim_tempo",           pd.DataFrame()),
        )
        gravar_ouro(s3, fato, "fato_vendas")
        metricas.append({"tabela": "fato_vendas", "linhas": len(fato), "status": "ok"})

        # Preview rápido
        log.info(f"\n  Preview fato_vendas:")
        log.info(f"    Total de itens: {len(fato)}")
        log.info(f"    Receita total:  R$ {fato['vl_liquido'].sum():,.2f}")
        log.info(f"    Margem total:   R$ {fato['vl_margem'].sum():,.2f}")
        log.info(f"    Margem média:   {fato['pct_margem_real'].mean():.1f}%")

    except Exception as exc:
        log.error(f"  ✗ Erro em fato_vendas: {exc}")
        metricas.append({"tabela": "fato_vendas", "linhas": 0, "status": "erro", "erro": str(exc)})

    ok = sum(1 for m in metricas if m["status"] == "ok")
    log.info(f"\n  Resumo Ouro: {ok}/{len(metricas)} tabelas criadas")
    return metricas
