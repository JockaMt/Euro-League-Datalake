PostgreSQL (OLTP)
      ↓ Airflow DAG
  Bronze (Parquet raw)
      ↓
  Prata (normalizado)
      ↓
   Ouro (star schema)
      ↓
  Trino (queries SQL)
      ↓
 Superset (dashboards)

subir container
- docker compose build superset
- docker compose build airflow
- docker compose up -d 

verificar saude dos containers
- docker logs -f hive-metastore
- docker logs -f airflow

executar
- rodar pipeline no airflow UI

minio 
- localhost:9001
- minioadmin minioadmin123

trino
- localhost:8080

airflow
- localhost:8082
- admin admin

superset
- localhost:8088
- admin admin
- database connections > + database 
- trino://trino@trino:8080/hive
- 
