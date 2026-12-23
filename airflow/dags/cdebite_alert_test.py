"""Alert test: one task that always fails, with the same email alert settings as the pipeline.

Trigger it manually to prove a failure alert is delivered without breaking the real pipeline.
No schedule and no retries, so the alert arrives immediately. Locally the email lands in
Mailpit (http://localhost:8025); with real SMTP settings in .env it goes to ALERT_EMAIL.
"""

import os
from datetime import datetime

from airflow.decorators import dag, task


@dag(
    dag_id="cdebite_alert_test",
    schedule=None,
    start_date=datetime(2026, 12, 1),
    catchup=False,
    default_args={
        "owner": "cdebite-data",
        "retries": 0,
        "email": [os.getenv("ALERT_EMAIL", "data-alerts@cdebite.local")],
        "email_on_failure": True,
    },
    tags=["cdebite", "test"],
    doc_md=__doc__,
)
def cdebite_alert_test():
    @task
    def forced_failure():
        raise RuntimeError("Forced failure to test the CDEBite email alert")

    forced_failure()


cdebite_alert_test()
