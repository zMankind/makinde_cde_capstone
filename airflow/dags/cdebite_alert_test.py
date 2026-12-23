"""Alert test: one task that always fails, wired to the same failure callback as the pipeline.

Trigger it manually to prove a failure reaches Slack without breaking the real pipeline.
No schedule, no retries (so the alert arrives immediately).
"""

from datetime import datetime

from airflow.decorators import dag, task
from alerts import notify_failure


@dag(
    dag_id="cdebite_alert_test",
    schedule=None,
    start_date=datetime(2026, 12, 1),
    catchup=False,
    default_args={"owner": "cdebite-data", "retries": 0, "on_failure_callback": notify_failure},
    tags=["cdebite", "test"],
    doc_md=__doc__,
)
def cdebite_alert_test():
    @task
    def forced_failure():
        raise RuntimeError("Forced failure to test the CDEBite Slack alert")

    forced_failure()


cdebite_alert_test()
