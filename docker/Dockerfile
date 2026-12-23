# CDEBite pipeline image: official Airflow + our Python code, DAGs and dependencies.
# Secrets are NEVER baked in: they're mounted or passed as env vars at runtime.
FROM apache/airflow:2.10.5-python3.11

# Python dependencies first (cached layer: only rebuilt when requirements change).
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

# Our code. /opt/airflow is on PYTHONPATH, so DAGs can `import extract...`.
COPY --chown=airflow:root extract/ /opt/airflow/extract/
COPY --chown=airflow:root airflow/dags/ /opt/airflow/dags/
COPY --chown=airflow:root airflow/plugins/ /opt/airflow/plugins/

# dbt in its OWN virtualenv: its pinned libraries would clash with Airflow's constraints.
RUN python -m venv /home/airflow/dbt-venv \
 && /home/airflow/dbt-venv/bin/pip install --no-cache-dir "dbt-core~=1.10.0" "dbt-snowflake~=1.10.0"

# dbt project (target/, logs/, dbt_packages/ are excluded by .dockerignore); packages installed at build.
COPY --chown=airflow:root dbt_cdebite/ /opt/airflow/dbt_cdebite/
RUN cd /opt/airflow/dbt_cdebite && /home/airflow/dbt-venv/bin/dbt deps --profiles-dir . \
 && chmod -R g+rwX /opt/airflow/dbt_cdebite

ENV PYTHONPATH=/opt/airflow \
    DBT_BIN=/home/airflow/dbt-venv/bin/dbt \
    DBT_PROJECT_DIR=/opt/airflow/dbt_cdebite \
    DBT_PROFILES_DIR=/opt/airflow/dbt_cdebite \
    DBT_TARGET_PATH=/tmp/dbt_target \
    DBT_LOG_PATH=/tmp/dbt_logs
