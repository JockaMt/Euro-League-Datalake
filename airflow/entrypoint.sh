#!/bin/bash
set -e

echo "Inicializando banco de metadados do Airflow..."
airflow db migrate

echo "Criando usuário admin..."
airflow users create \
  --username admin \
  --password admin \
  --firstname Admin \
  --lastname User \
  --role Admin \
  --email admin@lakehouse.com 2>/dev/null || echo "Usuário já existe."

echo "Iniciando scheduler em background..."
airflow scheduler &

echo "Iniciando webserver..."
exec airflow webserver
