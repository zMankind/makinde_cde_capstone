"""CDEBite unified data pipeline.

    start
      ├─ extract_postgres (TaskGroup: one task per table, in parallel)
      ├─ extract_s3_events
      └─ extract_gsheets
    → load_raw_to_snowflake
    → dbt_source_freshness → dbt_run (staging → intermediate → marts) → dbt_test → end

Determinism: every task uses Airflow's run_id and ds, so a rerun of the same
DAG run writes to the same lake paths and replaces the same RAW rows.

Backfilling S3 events: the source data covers October 2026, so trigger the
DAG with config {"s3_start_date": "2026-10-01", "s3_end_date": "2026-10-31"}.
Without config, S3 extraction processes ds plus a 3-day lookback.
"""

import os
from datetime import datetime, timedelta

from airflow.decorators import dag, task, task_group
from airflow.models.param import Param
from airflow.operators.bash import BashOperator
from airflow.operators.empty import EmptyOperator

DATE_OR_EMPTY = r"^$|^\d{4}-\d{2}-\d{2}$"
POSTGRES_TABLES = ["users", "restaurants", "orders", "payments", "order_items", "couriers"]
# dbt runs from its own virtualenv in the image; paths come from env vars set in the Dockerfile.
DBT = 'cd "$DBT_PROJECT_DIR" && "$DBT_BIN"'

default_args = {
    "owner": "cdebite-data",
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "retry_exponential_backoff": True,  # 5m, then ~10m
    "max_retry_delay": timedelta(minutes=30),
    # Failure alert: Airflow emails ALERT_EMAIL through its SMTP settings once retries are exhausted.
    "email": [os.getenv("ALERT_EMAIL", "data-alerts@cdebite.local")],
    "email_on_failure": True,
    "email_on_retry": False,
}


@dag(
    dag_id="cdebite_pipeline",
    schedule="@daily",
    start_date=datetime(2026, 12, 1),
    catchup=False,
    max_active_runs=1,
    default_args=default_args,
    tags=["cdebite", "capstone"],
    params={
        # Validated at trigger time: the form rejects anything but an empty value or a YYYY-MM-DD date.
        "s3_start_date": Param("", type="string", pattern=DATE_OR_EMPTY,
                               description="Backfill start, e.g. 2026-10-01 (leave empty for daily mode)"),
        "s3_end_date": Param("", type="string", pattern=DATE_OR_EMPTY,
                             description="Backfill end, e.g. 2026-10-31 (leave empty for daily mode)"),
    },
    doc_md=__doc__,
)
def cdebite_pipeline():
    start = EmptyOperator(task_id="start")
    end = EmptyOperator(task_id="end")

    @task_group(group_id="extract_postgres")
    def extract_postgres_group():
        @task
        def extract_table(table: str, **context):
            from extract.postgres_extract import extract_postgres  # imported at run time: fast DAG parsing

            return extract_postgres(run_id=context["run_id"], ingest_date=context["ds"], tables=[table])

        for table in POSTGRES_TABLES:
            extract_table.override(task_id=table)(table)

    @task
    def extract_s3_events(**context):
        from extract.s3_events_extract import extract_s3_events as run

        params = context["params"]
        return run(
            run_id=context["run_id"],
            ingest_date=context["ds"],
            run_date=context["ds"],
            start_date=params.get("s3_start_date") or None,
            end_date=params.get("s3_end_date") or None,
        )

    @task
    def extract_gsheets(**context):
        from extract.gsheets_extract import extract_gsheets as run

        return run(run_id=context["run_id"], ingest_date=context["ds"])

    @task
    def load_raw_to_snowflake(**context):
        from extract.snowflake_load import load_to_snowflake

        return load_to_snowflake(run_id=context["run_id"])

    # append_env=True: the dbt process inherits the container env (Snowflake settings, DBT_* paths).
    dbt_source_freshness = BashOperator(task_id="dbt_source_freshness",
                                        bash_command=f"{DBT} source freshness", append_env=True)
    dbt_run = BashOperator(task_id="dbt_run", bash_command=f"{DBT} run", append_env=True)
    dbt_test = BashOperator(task_id="dbt_test", bash_command=f"{DBT} test", append_env=True)

    extracts = [extract_postgres_group(), extract_s3_events(), extract_gsheets()]
    start >> extracts >> load_raw_to_snowflake() >> dbt_source_freshness >> dbt_run >> dbt_test >> end


cdebite_pipeline()
