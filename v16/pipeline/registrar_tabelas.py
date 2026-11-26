"""
registrar_tabelas.py
====================
Registra tabelas no HMS com caminhos s3://.
Funciona com bitsondatadev/hive-metastore que tem S3A pré-configurado.
"""
import os, logging, hmsclient
from hmsclient.genthrift.hive_metastore.ttypes import (
    Database, Table, StorageDescriptor, SerDeInfo, FieldSchema
)

logging.basicConfig(level=logging.INFO,
    format="%(asctime)s %(levelname)-8s %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger(__name__)

HMS_HOST = os.environ.get("HMS_HOST", "localhost")
HMS_PORT = int(os.environ.get("HMS_PORT", "9083"))

PIN  = "org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat"
POUT = "org.apache.hadoop.hive.ql.io.parquet.MapredParquetOutputFormat"
PSDE = "org.apache.hadoop.hive.ql.io.parquet.serde.ParquetHiveSerDe"

def col(n, t): return FieldSchema(name=n, type=t, comment="")

def hms(fn):
    with hmsclient.HMSClient(host=HMS_HOST, port=HMS_PORT) as c:
        return fn(c)

def criar_db(name):
    try:
        hms(lambda c: c.create_database(Database(name=name, parameters={})))
        log.info(f"  ✓ db: {name}")
    except Exception as e:
        if "AlreadyExists" in type(e).__name__:
            log.info(f"  → já existe: {name}")
        else:
            log.error(f"  ✗ db {name}: {e}")

def criar_tabela(db, nome, cols, location):
    label = f"{db}.{nome}"
    try:
        hms(lambda c: c.create_table(Table(
            tableName=nome, dbName=db, owner="airflow",
            tableType="EXTERNAL_TABLE",
            sd=StorageDescriptor(
                cols=cols, location=location,
                inputFormat=PIN, outputFormat=POUT, compressed=False,
                serdeInfo=SerDeInfo(serializationLib=PSDE,
                    parameters={"serialization.format": "1"}),
            ),
            parameters={"EXTERNAL": "TRUE"},
        )))
        log.info(f"  ✓ {label}")
    except Exception as e:
        if "AlreadyExists" in type(e).__name__:
            log.info(f"  → já existe: {label}")
        else:
            log.error(f"  ✗ {label}: {e}")

def main():
    log.info(f"HMS: {HMS_HOST}:{HMS_PORT}")

    log.info("── Databases")
    criar_db("bronze"); criar_db("prata"); criar_db("ouro")

    log.info("── BRONZE")
    criar_tabela("bronze","regioes",[col("id","bigint"),col("nome","string"),col("sigla","string"),col("_dt_ingestao","timestamp"),col("_fonte","string")],"s3a://bronze/regioes/")
    criar_tabela("bronze","lojas",[col("id","bigint"),col("codigo","string"),col("nome","string"),col("cidade","string"),col("estado","string"),col("cep","string"),col("id_regiao","bigint"),col("dt_abertura","date"),col("fl_ativa","boolean"),col("_dt_ingestao","timestamp"),col("_fonte","string")],"s3a://bronze/lojas/")
    criar_tabela("bronze","categorias_produto",[col("id","bigint"),col("nome","string"),col("codigo","string"),col("_dt_ingestao","timestamp"),col("_fonte","string")],"s3a://bronze/categorias_produto/")
    criar_tabela("bronze","produtos",[col("id","bigint"),col("codigo","string"),col("nome","string"),col("id_categoria","bigint"),col("subcategoria","string"),col("preco_custo","double"),col("preco_venda","double"),col("unidade","string"),col("fl_ativo","boolean"),col("_dt_ingestao","timestamp"),col("_fonte","string")],"s3a://bronze/produtos/")
    criar_tabela("bronze","formas_pagamento",[col("id","bigint"),col("descricao","string"),col("tipo","string"),col("fl_parcelavel","boolean"),col("max_parcelas","bigint"),col("_dt_ingestao","timestamp"),col("_fonte","string")],"s3a://bronze/formas_pagamento/")
    criar_tabela("bronze","clientes",[col("id","bigint"),col("nome","string"),col("email","string"),col("telefone","string"),col("cidade","string"),col("estado","string"),col("cep","string"),col("dt_cadastro","date"),col("fl_ativo","boolean"),col("_dt_ingestao","timestamp"),col("_fonte","string")],"s3a://bronze/clientes/")
    criar_tabela("bronze","pedidos",[col("id","bigint"),col("id_cliente","bigint"),col("id_loja","bigint"),col("dt_pedido","timestamp"),col("status","string"),col("total","double"),col("_dt_ingestao","timestamp"),col("_fonte","string")],"s3a://bronze/pedidos/")
    criar_tabela("bronze","itens_pedido",[col("id","bigint"),col("id_pedido","bigint"),col("id_produto","bigint"),col("id_forma_pagamento","bigint"),col("quantidade","bigint"),col("preco_unitario","double"),col("desconto","double"),col("_dt_ingestao","timestamp"),col("_fonte","string")],"s3a://bronze/itens_pedido/")

    log.info("── PRATA")
    criar_tabela("prata","regioes",[col("id","bigint"),col("nome","string"),col("sigla","string")],"s3a://prata/regioes/")
    criar_tabela("prata","lojas",[col("id","bigint"),col("codigo","string"),col("nome","string"),col("cidade","string"),col("estado","string"),col("id_regiao","bigint"),col("dt_abertura","date")],"s3a://prata/lojas/")
    criar_tabela("prata","categorias_produto",[col("id","bigint"),col("codigo","string"),col("nome","string")],"s3a://prata/categorias_produto/")
    criar_tabela("prata","produtos",[col("id","bigint"),col("codigo","string"),col("nome","string"),col("id_categoria","bigint"),col("subcategoria","string"),col("preco_custo","double"),col("preco_venda","double"),col("margem_pct","double"),col("unidade","string")],"s3a://prata/produtos/")
    criar_tabela("prata","formas_pagamento",[col("id","bigint"),col("descricao","string"),col("tipo","string"),col("grupo","string"),col("fl_parcelavel","boolean"),col("max_parcelas","bigint")],"s3a://prata/formas_pagamento/")
    criar_tabela("prata","clientes",[col("id","bigint"),col("nome","string"),col("email","string"),col("cidade","string"),col("estado","string"),col("dt_cadastro","date")],"s3a://prata/clientes/")
    criar_tabela("prata","pedidos",[col("id","bigint"),col("id_cliente","bigint"),col("id_loja","bigint"),col("dt_pedido","timestamp"),col("dt_data","date"),col("hr_pedido","bigint"),col("status","string"),col("total","double")],"s3a://prata/pedidos/")
    criar_tabela("prata","itens_pedido",[col("id","bigint"),col("id_pedido","bigint"),col("id_produto","bigint"),col("id_forma_pagamento","bigint"),col("quantidade","bigint"),col("preco_unitario","double"),col("vl_bruto","double"),col("vl_desconto","double"),col("vl_liquido","double")],"s3a://prata/itens_pedido/")

    log.info("── OURO")
    criar_tabela("ouro","dim_produto",[col("sk_produto","bigint"),col("cd_produto","string"),col("nm_produto","string"),col("cd_categoria","string"),col("nm_categoria","string"),col("ds_subcategoria","string"),col("vl_preco_custo","double"),col("vl_preco_venda","double"),col("pct_margem","double"),col("ds_unidade","string")],"s3a://ouro/dim_produto/")
    criar_tabela("ouro","dim_loja",[col("sk_loja","bigint"),col("cd_loja","string"),col("nm_loja","string"),col("nm_cidade","string"),col("sg_estado","string"),col("nm_regiao","string"),col("sg_regiao","string"),col("dt_abertura","date")],"s3a://ouro/dim_loja/")
    criar_tabela("ouro","dim_tipo_pagamento",[col("sk_tipo_pagamento","bigint"),col("ds_pagamento","string"),col("tp_pagamento","string"),col("ds_grupo","string"),col("fl_parcelavel","boolean"),col("nr_max_parcelas","bigint")],"s3a://ouro/dim_tipo_pagamento/")
    criar_tabela("ouro","dim_tempo",[col("sk_data","bigint"),col("dt_data","date"),col("nr_ano","bigint"),col("nr_mes","bigint"),col("nr_dia","bigint"),col("nr_trimestre","bigint"),col("ds_trimestre","string"),col("nm_mes","string"),col("ds_ano_mes","string"),col("nr_dia_semana","bigint"),col("ds_dia_semana","string"),col("fl_fim_semana","boolean")],"s3a://ouro/dim_tempo/")
    criar_tabela("ouro","fato_vendas",[col("sk_data","bigint"),col("sk_produto","bigint"),col("sk_loja","bigint"),col("sk_tipo_pagamento","bigint"),col("cd_pedido","bigint"),col("cd_item","bigint"),col("vl_quantidade","bigint"),col("vl_preco_unit","double"),col("vl_bruto","double"),col("vl_desconto","double"),col("vl_liquido","double"),col("vl_custo","double"),col("vl_margem","double"),col("pct_margem_real","double")],"s3a://ouro/fato_vendas/")

    log.info("✓ Concluído")

if __name__ == "__main__":
    main()
