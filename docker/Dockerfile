# Airflow image with the extractors, DAGs and dbt. No secrets are baked in.
FROM apache/airflow:2.10.5-python3.11

# dependencies first so this layer is cached
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

# /opt/airflow is on PYTHONPATH so the DAGs can import extract
COPY --chown=airflow:root extract/ /opt/airflow/extract/
COPY --chown=airflow:root airflow/dags/ /opt/airflow/dags/

# dbt gets its own virtualenv: its dependencies clash with Airflow's
RUN python -m venv /home/airflow/dbt-venv \
 && /home/airflow/dbt-venv/bin/pip install --no-cache-dir "dbt-core~=1.10.0" "dbt-snowflake~=1.10.0"

# dbt project; packages are installed at build time
COPY --chown=airflow:root dbt_cdebite/ /opt/airflow/dbt_cdebite/
RUN cd /opt/airflow/dbt_cdebite && /home/airflow/dbt-venv/bin/dbt deps --profiles-dir . \
 && chmod -R g+rwX /opt/airflow/dbt_cdebite

ENV PYTHONPATH=/opt/airflow \
    DBT_BIN=/home/airflow/dbt-venv/bin/dbt \
    DBT_PROJECT_DIR=/opt/airflow/dbt_cdebite \
    DBT_PROFILES_DIR=/opt/airflow/dbt_cdebite \
    DBT_TARGET_PATH=/tmp/dbt_target \
    DBT_LOG_PATH=/tmp/dbt_logs
