# Lakehouse de partidas

Este projeto usa a infraestrutura do `v16`, mas lê o PostgreSQL da atividade
anterior. O pipeline não altera o banco de origem; grava cópias Parquet em
MinIO nas camadas Bronze, Prata e Ouro.

```text
PostgreSQL europa_league (public)
  → Airflow
  → MinIO: bronze → prata → ouro
  → Hive Metastore / Trino
  → Superset
```

Na Ouro, `fato_partida_time` é modelada no grão de uma linha por time/partida e
se relaciona às dimensões `dim_tempo`, `dim_time`, `dim_competicao` e
`dim_local`.

## Iniciar

O Airflow precisa da senha do banco de origem. Informe-a no ambiente da sessão
do PowerShell, sem gravá-la nos arquivos do projeto:

```powershell
$env:SOURCE_PG_PASSWORD = Read-Host "Senha do PostgreSQL"
docker compose build superset
docker compose build airflow
docker compose up -d
```

## Executar e validar

1. Abra Airflow em `http://localhost:8083` (`admin` / `admin`).
2. Ative e execute a DAG `pipeline_partidas`.
3. Aguarde `ingestao_bronze`, `transformacao_prata`, `modelagem_ouro` e
   `registrar_metastore` concluírem com sucesso.
4. Execute as consultas de `sql\verificar.sql` no Superset, em **SQL Lab**.

Interfaces locais:

- MinIO: `http://localhost:9101`
- Trino: `http://localhost:8081`
- Airflow: `http://localhost:8083`
- Superset: `http://localhost:8089` (`admin` / `admin`)

No Superset, registre o Trino com a URI:

```text
trino://trino@trino:8080/hive
```

As consultas analíticas para gráficos estão em
[`sql/consultas_analiticas.sql`](sql/consultas_analiticas.sql). No Superset,
execute uma consulta, salve o resultado como dataset e crie gráficos e um
dashboard.

Os arquivos de SQL da atividade anterior na raiz (`dw_schema.sql`,
`etl_dw.sql` e `queries_dw.sql`) foram preservados. Eles criam/consultam o
esquema `dw` no PostgreSQL; o pipeline deste lakehouse lê as tabelas de origem
`public.team`, `public.country`, `public.competition` e `public.match` e publica
seu próprio esquema dimensional em `hive.ouro`.
