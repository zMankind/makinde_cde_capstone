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

ENV PYTHONPATH=/opt/airflow
