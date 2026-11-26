# Guia Completo do Projeto — Lakehouse de Partidas (Europa League)

Este documento explica **de ponta a ponta** como funciona este projeto, sua arquitetura, cada componente de infraestrutura, o código de transformação de dados, o modelo dimensional (Star Schema) e o papel de todos os arquivos do repositório.

---

## 1. Visão Geral e Objetivo do Projeto

O objetivo deste projeto é construir uma plataforma **Data Lakehouse** moderna utilizando a **Arquitetura Medallion (Bronze → Prata → Ouro)** para processar e analisar dados históricos de partidas de futebol (banco de dados `europa_league`).

### Como o projeto evoluiu:
1. **Atividade Anterior (Data Warehouse tradicional no PostgreSQL):**
   Os dados brutos estavam nas tabelas `public.team`, `public.country`, `public.competition` e `public.match` de um banco PostgreSQL. Na atividade anterior, você criava um schema `dw` dentro do próprio PostgreSQL usando SQL puro (`dw_schema.sql`, `etl_dw.sql`, `queries_dw.sql`).
2. **Referência de Infraestrutura (`v16/`):**
   A pasta `v16/` contém o projeto de exemplo de um Lakehouse de Vendas (`vendas_oltp`), que serviu de molde arquitetural.
3. **Projeto Atual (Lakehouse de Partidas na raiz):**
   Em vez de transformar os dados dentro do PostgreSQL, o projeto atual **lê** as tabelas originais do PostgreSQL sem alterá-las e constrói um Data Lakehouse completo fora dele:
   - Armazena arquivos colunares **Parquet** no **MinIO** (Object Storage compatível com AWS S3) divididos nos buckets `bronze`, `prata` e `ouro`.
   - Orquestra todo o pipeline em Python via **Apache Airflow**.
   - Cataloga os schemas e tabelas Parquet no **Apache Hive Metastore** (usando **MariaDB** como banco de metadados).
   - Processa consultas SQL distribuídas sobre os arquivos Parquet usando o motor **Trino**.
   - Exibe gráficos e dashboards analíticos no **Apache Superset**.

---

## 2. Fluxo da Arquitetura

```text
┌─────────────────────────────────────────────────────────────────────────┐
│ 1. FONTE DE DADOS (OLTP)                                                │
│    PostgreSQL (europa_league, porta 5433)                               │
│    Tabelas: public.team, public.country, public.competition, public.match│
└───────────────────────────────────┬─────────────────────────────────────┘
                                    │ (Leitura via SQLAlchemy + Pandas)
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ 2. ORQUESTRAÇÃO & PROCESSAMENTO (Apache Airflow - porta 8083)           │
│    DAG: pipeline_partidas (@daily)                                      │
│    Executa 4 tarefas sequenciais em Python:                             │
│      [1. ingestao_bronze] ──► [2. transformacao_prata]                  │
│               ──► [3. modelagem_ouro] ──► [4. registrar_metastore]      │
└─────────────────┬─────────────────────────────────────────┬─────────────┘
                  │ (Grava arquivos .parquet via S3/boto3)  │ (Thrift :9083)
                  ▼                                         ▼
┌─────────────────────────────────────────┐   ┌───────────────────────────┐
│ 3. ARMAZENAMENTO (MinIO S3 - 9100/9101) │   │ 4. CATÁLOGO DE METADADOS  │
│    - s3://bronze/ (Dados brutos + meta) │   │    Hive Metastore (:9084) │
│    - s3://prata/  (Dados limpos/tipados)│◄──┤    + MariaDB (metastore_db│
│    - s3://ouro/   (Star Schema: 5 tabs) │   │    Mapeia Parquet -> SQL  │
└─────────────────┬───────────────────────┘   └─────────────▲─────────────┘
                  │                                         │
                  └───────────────────┬─────────────────────┘
                                      │ (Lê metadados do Hive e Parquet do S3)
                                      ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ 5. MOTOR DE CONSULTA DISTRIBUÍDO (Trino - porta 8081)                   │
│    Catálogo: hive | Schemas: hive.bronze, hive.prata, hive.ouro         │
└─────────────────────────────────────┬───────────────────────────────────┘
                                      │ (URI: trino://trino@trino:8080/hive)
                                      ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ 6. VISUALIZAÇÃO & BI (Apache Superset - porta 8089)                     │
│    SQL Lab, Datasets, Gráficos e Dashboards                             │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Serviços do Docker Compose (`docker-compose.yml`)

Todos os serviços rodam conectados na mesma rede bridge chamada `lakehouse`:

| Serviço | Imagem / Build | Porta no Host → Container | Função no Projeto |
| :--- | :--- | :--- | :--- |
| **`minio`** | `minio/minio:latest` | `9100:9000` (API S3)<br>`9101:9001` (Console Web) | Simula o AWS S3 localmente. Guarda todos os arquivos `.parquet` das camadas. Credenciais: `minioadmin` / `minioadmin123`. |
| **`minio-init`** | `minio/mc:latest` | *(Sem porta - roda e sai)* | Container auxiliar que aguarda o MinIO ficar saudável e cria automaticamente os 4 buckets: `bronze`, `prata`, `ouro` e `warehouse`. |
| **`mariadb`** | `mariadb:10.5` | `3306` (interno) | Banco relacional que guarda os metadados internos do Hive Metastore (banco `metastore_db`, usuário `hive`). |
| **`hive-metastore`** | `bitsondatadev/hive-metastore:latest` | `9084:9083` (Thrift) | Catálogo de dados. Sabe quais bancos (`bronze`, `prata`, `ouro`), tabelas, colunas e tipos existem e em qual caminho `s3a://...` do MinIO estão os arquivos Parquet correspondentes. |
| **`trino`** | `trinodb/trino:380` | `8081:8080` | Query Engine SQL. Não armazena dados: quando recebe um `SELECT`, pergunta ao Hive Metastore onde estão os Parquets no MinIO, lê os arquivos direto do S3 e executa o SQL em memória. |
| **`superset`** | Build de `./superset/Dockerfile` (`apache/superset:3.1.0` + driver `sqlalchemy-trino`) | `8089:8088` | Ferramenta de BI e visualização. Conecta-se ao Trino para rodar queries no SQL Lab e montar gráficos. Login: `admin` / `admin`. |
| **`postgres-airflow`** | `postgres:15-alpine` | `5432` (interno) | Banco de metadados exclusivo do Airflow (guarda histórico de DAGs, tasks, usuários). |
| **`airflow`** | Build de `./airflow/Dockerfile` (`apache/airflow:2.10.3-python3.11`) | `8083:8080` | Orquestrador do pipeline. Roda o `scheduler` e o `webserver` no mesmo container (`LocalExecutor`). Login: `admin` / `admin`. |

> **E onde está o banco de origem `europa_league`?**
> O serviço `airflow` está configurado para buscar o banco PostgreSQL de origem na máquina host (`POSTGRES_HOST: host.docker.internal`, `POSTGRES_PORT: 5433`, `POSTGRES_DB: europa_league`, `POSTGRES_USER: europa_user`) usando a senha definida na variável de ambiente `SOURCE_PG_PASSWORD` (no shell ou no arquivo `.env`).

---

## 4. Detalhamento das Camadas de Dados (Arquitetura Medallion)

O código do pipeline fica na pasta `pipeline/` e é acionado pela DAG `dags/pipeline_partidas.py`.

### 4.1. Camada Bronze (`pipeline/bronze.py`)
- **Objetivo:** Ingestão bruta (*raw*) das 4 tabelas do PostgreSQL (`team`, `country`, `competition`, `match`).
- **Como funciona:**
  1. Conecta ao PostgreSQL via SQLAlchemy e executa `SELECT * FROM "public"."{tabela}"`.
  2. Adiciona duas colunas de auditoria/rastreabilidade:
     - `_dt_ingestao`: timestamp UTC do momento da leitura.
     - `_fonte`: string identificando a origem (ex.: `postgres/public/match`).
  3. Converte o DataFrame Pandas para Parquet (compressão Snappy) usando PyArrow em memória e envia ao MinIO via `boto3`.
- **Caminho no MinIO:**
  `s3://bronze/{tabela}/dt_ingestao=YYYY-MM-DD/{tabela}.parquet`

---

### 4.2. Camada Prata (`pipeline/prata.py`)
- **Objetivo:** Limpeza, padronização de strings, conversão de tipos (casting), remoção de nulos inválidos e desduplicação.
- **Como funciona:** Lê o Parquet da camada Bronze daquela data (`dt_ingestao`) e aplica regras específicas por tabela:
  - **`team` e `country`:** Mantém apenas `id` e `name`, aplica `.strip()` nos nomes, remove linhas com `id` ou `name` nulos/vazios, remove duplicatas por `id` e garante `id` como `int64`.
  - **`competition`:** Mantém `id`, `name`, `country_id`, limpa espaços de `name`, remove duplicatas por `id` e converte `country_id` para inteiro anulável (`Int64`).
  - **`match`:** Seleciona as 11 colunas de negócio (`id`, `match_date`, `season`, `round`, `team_id`, `opponent_id`, `competition_id`, `location`, `team_score`, `opponent_score`, `team_points`), converte `match_date` para timestamp/datetime, aplica `.strip()` em `round` e `location`, tipa IDs e placares como inteiros, `team_points` como numérico (`float/double`) e descarta partidas sem `id`, `match_date`, `team_id`, `opponent_id`, `team_score` ou `opponent_score`.
- **Caminho no MinIO:**
  `s3://prata/{tabela}/dt_ingestao=YYYY-MM-DD/{tabela}.parquet`

---

### 4.3. Camada Ouro (`pipeline/ouro.py`)
- **Objetivo:** Modelagem dimensional em **Esquema Estrela (Star Schema)** pronta para BI e consultas analíticas.
- **Como funciona:** Lê as 4 tabelas limpas da camada Prata, gera chaves substitutas (*Surrogate Keys* — `sk_*`) e constrói **4 tabelas de dimensão** e **1 tabela fato**:

#### Dimensões geradas:
1. **`dim_tempo`**:
   - Extraída das datas únicas de `match_date`.
   - Colunas: `sk_tempo` (inteiro no formato `YYYYMMDD`, ex: `20210526`), `data`, `dia`, `mes`, `ano`, `trimestre` (1 a 4), `dia_semana` (0=Segunda a 6=Domingo).
2. **`dim_time`**:
   - Ordena os times por `id` e gera `sk_time` sequencial (`1, 2, ...`).
   - Colunas: `sk_time`, `id_origem`, `nome`, `pais` (mantido como `NULL`, igual ao `etl_dw.sql` original).
3. **`dim_competicao`**:
   - Faz `LEFT JOIN` entre `competition` e `country` (via `country_id`) para trazer o nome do país da competição.
   - Colunas: `sk_competicao` (sequencial), `id_origem`, `nome`, `pais`.
4. **`dim_local`**:
   - Extrai os valores únicos de `location` das partidas (ex: `Home`, `Away`, `Neutral`).
   - Colunas: `sk_local` (sequencial), `descricao`.

#### Tabela Fato gerada:
5. **`fato_partida_time`**:
   - **Grão da fato:** Uma linha por **time por partida** (ou seja, cada partida possui a perspectiva do time e a do adversário, exatamente como na tabela `match` de origem).
   - **Chaves Estrangeiras (FKs para as dimensões):**
     - `sk_tempo` → `dim_tempo`
     - `sk_time` → `dim_time` (time principal da linha)
     - `sk_adversario` → `dim_time` (Role-Playing Dimension apontando para a mesma `dim_time`)
     - `sk_competicao` → `dim_competicao`
     - `sk_local` → `dim_local`
   - **Atributos degenerados / contexto:** `id_partida_origem`, `temporada`, `rodada`.
   - **Métricas calculadas:**
     - `gols_pro` (`team_score`)
     - `gols_contra` (`opponent_score`)
     - `saldo_gols` (`team_score - opponent_score`)
     - `vitoria` (`1` se `saldo_gols > 0`, senão `0`)
     - `empate` (`1` se `saldo_gols == 0`, senão `0`)
     - `derrota` (`1` se `saldo_gols < 0`, senão `0`)
     - `pontos` (`team_points`)
- **Caminho no MinIO:**
  `s3://ouro/{tabela}/{tabela}.parquet` *(Substitui o snapshot dimensional completo a cada execução).*

---

### 4.4. Registro no Catálogo (`pipeline/registrar_tabelas.py`)
- **Objetivo:** Permitir que o Trino enxergue os arquivos Parquet do MinIO como tabelas SQL.
- **Como funciona:**
  - Conecta via protocolo Apache Thrift (`hmsclient`) ao `hive-metastore:9083`.
  - Cria 3 databases (schemas) no Hive: `bronze`, `prata` e `ouro`.
  - Registra cada tabela como `EXTERNAL_TABLE` apontando para `s3a://{camada}/{tabela}/` com formato `ParquetHiveSerDe`.
  - Como o Trino está configurado com `hive.recursive-directories=true` (em `trino/catalog/hive.properties`), ele lê automaticamente os arquivos `.parquet` mesmo dentro das subpastas `dt_ingestao=YYYY-MM-DD/` das camadas Bronze e Prata.

---

## 5. Mapa de Todos os Arquivos do Repositório

```text
project3/
├── README.md                     # Instruções rápidas de inicialização e uso
├── GUIA_DO_PROJETO.md            # Este guia completo do projeto
├── docker-compose.yml            # Definição dos 8 containers do Lakehouse
├── .env                          # Variável SOURCE_PG_PASSWORD para o Docker Compose
├── requirements.txt              # Dependências Python para execução local do pipeline
│
├── dags/
│   └── pipeline_partidas.py      # DAG do Airflow (agenda e encadeia as 4 tasks)
│
├── pipeline/
│   ├── config.py                 # Variáveis de ambiente, URI do Postgres e credenciais MinIO/HMS
│   ├── bronze.py                 # Extração do Postgres -> Parquet no bucket s3://bronze
│   ├── prata.py                  # Limpeza e tipagem -> Parquet no bucket s3://prata
│   ├── ouro.py                   # Construção do Star Schema -> Parquet no bucket s3://ouro
│   ├── registrar_tabelas.py      # Registro de schemas e tabelas externas no Hive Metastore
│   └── run.py                    # Script CLI opcional para rodar o pipeline manualmente via terminal
│
├── sql/
│   ├── verificar.sql             # Queries SQL para testar se Bronze, Prata e Ouro estão visíveis no Trino
│   ├── consultas_analiticas.sql  # 6 consultas analíticas de negócio adaptadas para o Trino (hive.ouro.*)
│   └── update_derby_locations.sh # Script legado de manutenção de metadados Hive
│
├── airflow/
│   ├── Dockerfile                # Imagem customizada do Airflow 2.10.3 com pandas, pyarrow, boto3, hmsclient
│   ├── start.sh                  # Inicializa o banco do Airflow, cria usuário admin e sobe scheduler + webserver
│   ├── entrypoint.sh             # Script auxiliar de entrypoint
│   └── requirements.txt          # Lista de pacotes Python do Airflow
│
├── superset/
│   └── Dockerfile                # Imagem customizada do Superset 3.1.0 com driver sqlalchemy-trino
│
├── hive/
│   ├── metastore-site.xml        # Configuração principal do Hive Metastore (MariaDB + credenciais S3A do MinIO)
│   ├── hive-site.xml             # Configuração auxiliar do Hive
│   └── core-site.xml             # Configuração Hadoop Core
│
├── trino/
│   ├── catalog/
│   │   ├── hive.properties           # Conecta o catálogo "hive" do Trino ao Hive Metastore e ao MinIO
│   │   └── postgres_fonte.properties # Catálogo opcional para conexão direta via JDBC
│   └── etc/
│       ├── config.properties     # Configurações de coordenador/worker e memória do Trino
│       ├── jvm.config            # Flags da máquina virtual Java (JVM) para o Trino
│       └── node.properties       # Identificação do nó e ambiente do Trino
│
├── dw_schema.sql                 # [Atividade Anterior] DDL do Star Schema no PostgreSQL (schema dw)
├── etl_dw.sql                    # [Atividade Anterior] Carga SQL do Star Schema dentro do PostgreSQL
├── queries_dw.sql                # [Atividade Anterior] 6 consultas analíticas originais no PostgreSQL
│
├── postgres-source/
│   └── init.sql                  # Script de exemplo herdado do template v16 (vendas_oltp)
└── v16/                          # Projeto de referência anterior (Lakehouse de Vendas)
```

---

## 6. Consultas Analíticas Dispostas na Camada Ouro (`sql/consultas_analiticas.sql`)

Depois que o pipeline roda no Airflow, os dados na camada Ouro (`hive.ouro.*`) respondem a 6 perguntas analíticas principais no Trino / Superset:

1. **Classificação de uma liga em uma temporada:** Soma pontos, vitórias, empates, derrotas e saldo de gols por time (ex: *Premier League* na temporada *2021*), ordenando pelos primeiros colocados.
2. **Gols médios por temporada:** Mostra a evolução da quantidade de partidas e média de gols marcados por temporada.
3. **Aproveitamento por local (`Home` vs `Away`):** Calcula o percentual de vitórias jogando em casa ou fora.
4. **Média de gols por competição e país:** Agrupa o desempenho ofensivo por país e liga.
5. **Confronto direto (*Head-to-Head*):** Usa dois `JOIN`s na `dim_time` (`sk_time` e `sk_adversario`) para comparar confrontos como *Real Madrid x Barcelona*.
6. **Sazonalidade de gols (Ano e Trimestre):** Faz `JOIN` com a `dim_tempo` para somar os gols ao longo dos anos e trimestres.

---

## 7. Resumo do Passo a Passo de Operação

1. **Definir a senha do PostgreSQL de origem:**
   Ter a variável `SOURCE_PG_PASSWORD` configurada no arquivo `.env` na raiz do projeto.
2. **Construir e subir os containers:**
   ```bash
   docker compose build superset airflow
   docker compose up -d
   ```
3. **Executar o Pipeline no Airflow:**
   - Acessar `http://localhost:8083` (`admin` / `admin`).
   - Ativar e disparar (*Trigger*) a DAG `pipeline_partidas`.
4. **Conferir os Arquivos no MinIO (Opcional):**
   - Acessar `http://localhost:9101` (`minioadmin` / `minioadmin123`) e navegar pelos buckets `bronze`, `prata` e `ouro`.
5. **Consultar e Criar Gráficos no Superset:**
   - Acessar `http://localhost:8089` (`admin` / `admin`).
   - Conectar o banco **Trino** com a URI `trino://trino@trino:8080/hive`.
   - Rodar as queries de `sql/verificar.sql` e `sql/consultas_analiticas.sql` no **SQL Lab** e criar os gráficos/dashboards.
