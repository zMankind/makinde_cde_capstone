"""Failure notification for Airflow tasks.

Posts to a Slack incoming webhook when SLACK_WEBHOOK_URL is set; otherwise
logs the alert loudly (so a missing webhook never hides a failure).
"""

import json
import logging
import os
import urllib.request

log = logging.getLogger(__name__)


def notify_failure(context) -> None:
    ti = context["task_instance"]
    message = (
        f":red_circle: *CDEBite pipeline failure*\n"
        f"*DAG:* {ti.dag_id}   *Task:* {ti.task_id}   *Try:* {ti.try_number}\n"
        f"*Run:* {context.get('run_id')}\n"
        f"*Error:* {str(context.get('exception'))[:300]}\n"
        f"*Log:* {ti.log_url}"
    )
    webhook = os.getenv("SLACK_WEBHOOK_URL", "").strip()
    if not webhook.startswith("https://"):
        log.error("ALERT (no Slack webhook configured): %s", message)
        return
    try:
        req = urllib.request.Request(
            webhook,
            data=json.dumps({"text": message}).encode(),
            headers={"Content-Type": "application/json"},
        )
        urllib.request.urlopen(req, timeout=10)
    except Exception as exc:  # an alerting failure must not mask the original failure
        log.error("Could not send Slack alert (%s). Alert was: %s", exc, message)
