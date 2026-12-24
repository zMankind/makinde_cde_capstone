"""Read-only connection to the Supabase (production) Postgres source."""

import os

import psycopg2

from extract.utils.ssm import get_parameter

SSM_PARAM = os.getenv("SUPABASE_SSM_PARAM", "/production/supabase/database/credentials")
SCHEMA = "cde_capstone_project"


def get_connection():
    creds = get_parameter(SSM_PARAM)  # fetched at runtime, never stored
    conn = psycopg2.connect(
        host=creds["host"],
        port=5432,
        dbname=creds["database_name"],
        user=creds["username"],
        password=creds["password"],
        sslmode="require",
        connect_timeout=10,
        # fail fast on a dropped connection instead of hanging
        keepalives=1,
        keepalives_idle=30,
        keepalives_interval=10,
        keepalives_count=3,
        options="-c statement_timeout=120000",
    )
    conn.set_session(readonly=True)  # production: Postgres itself rejects any write
    return conn
