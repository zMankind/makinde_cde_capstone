#!/usr/bin/env bash
# Run dbt locally with settings from .env.  Usage: scripts/dbt.sh build
set -euo pipefail
cd "$(dirname "$0")/.."
set -a; source .env; set +a
export SNOWFLAKE_PRIVATE_KEY_PATH="${HOME}/.snowflake/cdebite_rsa_key.p8"
DBT="${DBT_BIN:-/usr/local/anaconda3/envs/cdebite-dbt/bin/dbt}"
exec "$DBT" "$@" --project-dir dbt_cdebite --profiles-dir dbt_cdebite
