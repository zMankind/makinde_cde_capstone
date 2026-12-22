"""Snowflake connection for pipelines: key-pair auth, least-privilege role.

Settings come from environment variables (.env locally, Airflow env in Docker).
"""

import os

import snowflake.connector


def get_connection(schema: str = "RAW"):
    key_path = os.path.expanduser(
        os.getenv("SNOWFLAKE_PRIVATE_KEY_PATH", "~/.snowflake/cdebite_rsa_key.p8").split("#")[0].strip()
    )
    return snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],  # CDEBITE_SVC: key-pair only, no password/MFA
        authenticator="SNOWFLAKE_JWT",
        private_key_file=key_path,
        role=os.getenv("SNOWFLAKE_ROLE", "CDEBITE_TRANSFORMER"),
        warehouse=os.getenv("SNOWFLAKE_WAREHOUSE", "CDEBITE_WH"),
        database=os.getenv("SNOWFLAKE_DATABASE", "CDEBITE"),
        schema=schema,
        login_timeout=60,
        network_timeout=300,
    )
