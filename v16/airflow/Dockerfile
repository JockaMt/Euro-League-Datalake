FROM apache/airflow:2.10.3-python3.11

USER root
RUN apt-get update \
 && apt-get install -y --no-install-recommends gcc libpq-dev \
 && rm -rf /var/lib/apt/lists/*

COPY start.sh /opt/airflow/start.sh
RUN chmod +x /opt/airflow/start.sh

USER airflow
COPY requirements.txt /tmp/airflow-requirements.txt

# NÃO instalar SQLAlchemy — Airflow 2.10.x usa 1.4.x internamente
# Instalar SQLAlchemy>=2.0 quebra os models do Airflow (TaskInstance etc)
# Nosso código pipeline funciona com SQLAlchemy 1.4.x normalmente
RUN pip install --no-cache-dir \
    --no-deps boto3==1.34.0 \
 && pip install --no-cache-dir \
    pandas==2.2.0 \
    pyarrow==15.0.0 \
    psycopg2-binary==2.9.9 \
    hmsclient==0.1.1

ENTRYPOINT ["/opt/airflow/start.sh"]