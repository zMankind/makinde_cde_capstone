# Build Log

## 2026-12-17: Repo skeleton and .gitignore
- **What:** Created the folder structure from CLAUDE.md §5 (terraform, extract, airflow, dbt,
  docker, CI workflows, docs). Empty folders hold a `.gitkeep` because git doesn't track empty
  directories. CLAUDE.md (assistant briefing) is kept locally and gitignored, not committed.
- **Key decision:** `.gitignore` written *before* the first commit, so `.env`, GCP key files,
  Terraform state and `profiles.yml` can never be staged by accident. `.env.example` holds
  placeholders only; Supabase credentials are fetched from SSM at runtime and never stored locally.
- **Remember for README/slides:** "security by default": secrets live in SSM, `.env` or GitHub
  Secrets, never in git.
- **Environment notes:** AWS CLI not yet installed (`brew install awscli`); system Python is
  3.9, so we'll use a 3.11 venv to match the Airflow image.

## 2026-12-17: AWS CLI + access checks
- **What:** Installed AWS CLI v2 via the official .pkg (Homebrew compiled from source on this
  Intel Mac: far too slow). `aws configure` with region `eu-central-1`. Verified identity as IAM
  user `akinola_makinde`.
- **SSM:** `/production/supabase/database/credentials` is visible. Type is **String**, not
  SecureString (unencrypted). Code still uses `WithDecryption=True`. *README point:* recommend
  SecureString + KMS.
- **Source S3:** `s3://cde-capstone-project/cdebite/{app_events,driver_gps_pings}/year=/month=/day=/part-000.snappy.parquet`.
  31 daily partitions each (October 2026), ~7 MB per entity: small data, so pandas/awswrangler is enough.
- **Design note:** the data is historical (Oct 2026), so a `@daily` DAG keyed on `{{ ds }}`
  would find nothing for today's date. We'll need a backfill over Oct 1–31 or a configurable
  run date: decide in Phase 2/5.

## 2026-12-17: Python env + Supabase connection test
- **Env:** conda env `cdebite`, Python 3.11.13 (matches the Airflow image). Conda avoids
  Homebrew's from-source builds on Intel. Installed boto3, psycopg2-binary, python-dotenv.
- **Code:** `extract/utils/ssm.py` (fetch an SSM param, parse JSON) and `extract/check_supabase.py`
  (read-only smoke test). The session is opened with `readonly=True`, so Postgres itself rejects
  writes: defence in depth for the "SELECT only on production" rule.
- **SSM payload keys:** `host`, `database_name`, `username`, `password` (no port, so 5432).
  The direct host works over IPv4 with `sslmode=require`; no pooler needed.
- **Source facts:** schema **`cde_capstone_project`**; table names are **lowercase**.

  | table | cols | rows | incremental key |
  |---|---|---|---|
  | users | 8 | 2,000 | updated_at |
  | restaurants | 11 | 120 | updated_at |
  | orders | 18 | 15,500 | updated_at |
  | order_items | 8 | 38,754 | none (full load) |
  | payments | 10 | 17,327 | updated_at |
  | couriers | 6 | 150 | none (full load) |
- **Differences from the brief:** `orders` has 2 extra columns, `delivery_latitude` and
  `delivery_longitude` (useful later for transit distance vs GPS pings). Postgres timestamps are
  real `timestamptz`, so mixed-format date grime will likely be in Sheets/S3, not here.
- **Early grime signal:** 17,327 payments for 15,500 orders means ~1.8k extra rows from retries
  and multiple attempts. Dedup in staging.

## 2026-12-22: Google Sheets access + check
- **Setup:** 4 sheets copied to my Drive and shared (Viewer) with a GCP service account. Key file
  `gcp-sa-cdebite.json` lives in the repo folder and is gitignored. Sheets API and Drive API enabled.
- **Code:** `extract/check_gsheets.py` uses **read-only OAuth scopes** (`spreadsheets.readonly`,
  `drive.readonly`), so the service account can't edit the sheets even by mistake. `openall()`
  finds every sheet shared with it, so there are no hard-coded IDs.
- **Findings:**

  | spreadsheet title | rows | note |
  |---|---|---|
  | Copy of courier_shifts_incentives | 3,472 | |
  | Copy of marketing_campaigns_promos | 5 | tiny lookup |
  | Copy of restuarant_commission_contracts | 240 | **typo in title**; 240 contracts for 120 restaurants means about 2 contract versions each (changing terms over time) |
  | Copy of support_refunds_disputes | 662 | |
- Columns match the shared data dictionary exactly; one tab (`Sheet1`) per spreadsheet.
- **Tooling note:** `conda run` hit "permission denied"; call `/usr/local/anaconda3/envs/cdebite/bin/python`
  directly, or `conda activate cdebite` in the terminal.

## 2026-12-22: Snowflake login check: MFA blocks password login
- `.env` created in the repo root (gitignored). The first login gave a 404: the account identifier
  was still an example value. After fixing it, the host resolves, but the login **times out**,
  because the user has **MFA** and a script can't approve the Duo push.
- **Decision (later):** switch programmatic access to **key-pair authentication** (RSA key; public key
  set on the Snowflake user; private key file gitignored). The same key serves Terraform, the Python
  loader, dbt and Airflow. *README/security point:* no passwords in pipelines, and MFA stays on for humans.

## 2026-12-22: Phase 1, Terraform bootstrap + lake bucket
- **Bootstrap** (`terraform/bootstrap`, local state): state bucket `cdebite-tfstate-340752803932`
  with versioning, SSE-S3, all public access blocked and `prevent_destroy`.
- **Blocker:** the course IAM user lacks `dynamodb:CreateTable` (and can't read its own IAM policies).
  **Decision:** use **S3 native state locking** (`use_lockfile = true`, Terraform >= 1.10) instead of
  DynamoDB, which is deprecated for locking. Same guarantee (remote state + lock), no extra service.
  Asked the instructor for IAM permissions (pipeline user + Snowflake integration role).
- **Main** (`terraform/main`, S3 backend key `main/terraform.tfstate`): data lake bucket
  `cdebite-lake-340752803932` with versioning, SSE-S3, public access blocked, and a lifecycle
  rule expiring non-current versions after 30 days (keeps rerun overwrites from growing cost).
- *README points:* least privilege, encryption at rest, why the state is remote, why S3 locking.

## 2026-12-22: Snowflake key-pair auth + service user
- RSA key pair generated in `~/.snowflake/` (outside the repo; private key mode 600, unencrypted so
  automation can use it). `.env` gets `SNOWFLAKE_PRIVATE_KEY_PATH`.
- **Debugging path:** a password login timed out (MFA). Key-pair on my own user gave
  "JWT token is invalid": the fingerprint matched, but my user was created **lowercase-quoted**
  (`"akinolamakinde13"`) and the connector upper-cases the user in the JWT, so the name never
  matched. A temporary DNS glitch also caused one false alarm.
- **Fix:** dedicated **service user `CDEBITE_SVC`** (`TYPE = SERVICE`: key-pair only, no password,
  no MFA). Humans keep MFA; pipelines get their own identity. *README security point.*
- It has `ACCOUNTADMIN` for now, because Terraform needs it for the storage integration. The
  loader, dbt and Airflow will move to a least-privilege role that Terraform creates.
- **Discovery:** the Snowflake account is in **AWS_EU_CENTRAL_2 (Zurich)**, not Frankfurt. S3 reads
  from the Frankfurt lake are cross-region (small egress cost). Note in the README.
- **Decision:** stay on the Zurich Snowflake account for now (the brief says Frankfurt). A Snowflake
  account's region can't be changed; moving means a new trial and re-creating `CDEBITE_SVC` with the
  same public key. *README:* list as a known deviation, with the cross-region read cost.

## 2026-12-22: Checked plan against the official guide
- Guide: https://github.com/zMankind/CDE-Capstone-Project-Cohort-3 (README only).
- The plan is within the guide. Clarifications: the state backend only needs object storage (no
  DynamoDB); "Frankfurt" refers to the AWS data, so the Zurich Snowflake account is fine.
- **Must-haves to watch:** IAM *must* be Terraformed (waiting on instructor permissions; the guide
  only grants S3 + SSM). Bring the hand-made `CDEBITE_SVC` user and its grants under Terraform via import.

## 2026-12-22: Phase 1, Snowflake objects via Terraform
- Provider `snowflakedb/snowflake` v2.25, logging in as `CDEBITE_SVC` (key-pair). Account values sit in
  a gitignored `terraform.tfvars` (template: `example.tfvars`).
- Created 17 objects: warehouse `CDEBITE_WH` (XSMALL, auto-suspend 60s, initially suspended), database
  `CDEBITE`, schemas RAW / STAGING / INTERMEDIATE / MARTS / **SNAPSHOTS** (extra schema for dbt SCD2),
  role `CDEBITE_TRANSFORMER` (granted to SYSADMIN and CDEBITE_SVC) with usage + create rights per schema.
- **Verified least privilege:** as CDEBITE_TRANSFORMER we can create/drop tables in RAW, and
  `CREATE DATABASE` is denied. `.env` now uses this role + `CDEBITE_WH` (no ACCOUNTADMIN for pipelines).
- Gotcha: one "Done" apply hadn't actually run (state unchanged). Always check `Apply complete!`.

## 2026-12-22: Service user imported into Terraform
- `terraform/main/snowflake_users.tf`: `import` blocks bring the hand-made `CDEBITE_SVC` user and its
  ACCOUNTADMIN grant under Terraform. Only the very first creation (chicken-and-egg: Terraform needs a
  user to log in) was manual. The public key is read from `~/.snowflake/cdebite_rsa_key.pub`.
- Matched the user's existing settings in config (login/display name, `default_secondary_roles_option = "ALL"`)
  so the import changed nothing real; the only diff was the provider's `mins_to_unlock = -1` placeholder.
  The re-plan afterwards showed "No changes". *Interview point: import vs re-create.*

## 2026-12-22: Phase 2, shared extraction helpers
- `extract/utils/naming.py`: snake_case column names (`'Order ID '`→`order_id`, `placedAt`→`placed_at`),
  de-duplicates collisions (`email`, `email_2`), prefixes names starting with a digit. Names only;
  values are never touched (raw stays raw).
- `extract/utils/s3_writer.py`: adds `_loaded_at` (UTC), `_source_system`, `_run_id`; writes Snappy
  Parquet to `raw/<source>/<entity>/ingest_date=YYYY-MM-DD/run_id=<run_id>/data.parquet`.
  **Idempotent:** the key depends only on the run's identity, so a rerun overwrites its own file.
  Airflow run_ids are made path-safe (`:` and `+` replaced).
- `extract/utils/watermark.py`: incremental high-water mark per entity in
  `s3://<lake>/_state/watermarks/...json`. It records each run's `from`/`to` window, so a **rerun reuses
  its original window** (otherwise a rerun would load nothing and overwrite good data with an empty
  file). Committed only after the data write succeeds. *Interview point: incremental + idempotent together.*
- Tested locally (no AWS). Note: pandas 3 turns `None` into `NaN` at DataFrame creation; values are otherwise identical.
- Added `requirements.txt`.

## 2026-12-22: Phase 2, Postgres extractor
- `extract/postgres_extract.py` + shared `extract/utils/pg.py` (read-only connection via SSM).
  4 incremental tables (users, restaurants, orders, payments: window `(from, to]` on `updated_at`) and
  2 full-load tables (order_items, couriers). Write to the lake first, then commit the watermark.
  CLI: `python -m extract.postgres_extract [--tables ...] [--dry-run]`; Airflow calls `extract_postgres(run_id, ingest_date)`.
- **Reruns are idempotent:** a rerun reuses its recorded window (`from` *and* `to`), so it reproduces the same rows.
- **Reliability issue found:** on a flaky network (iPhone hotspot) a query hung forever with 0% CPU.
  Fix: TCP keepalives (detects a dead link in ~60s), `statement_timeout = 2 min`, and a per-table
  retry (3 attempts, reconnect, 5s/10s backoff). *README/interview: fail fast + retry > hang.*
- Dry run (first-ever run = full load): users 2,000 · restaurants 120 · orders 15,500 · payments 17,327 ·
  order_items 38,754 · couriers 150. All match the source counts.
- Max `updated_at`: orders 2026-11-01, restaurants 2026-11-11. The source data is historical (Oct–Nov 2026).
- **First real load (`--run-id initial_load`):** all 6 files landed under `raw/postgres/<table>/ingest_date=2026-12-22/run_id=initial_load/`.
  Verified by reading back: row counts match the source exactly; every file has `_loaded_at`, `_source_system`,
  `_run_id`. 4 watermarks recorded. The run took ~7 min over the hotspot.
- TODO: a second run with the same run_id should show 2 S3 versions per file and identical counts (idempotency screenshot for the slides).

## 2026-12-22: Phase 2, S3 events extractor
- `extract/s3_events_extract.py`: reads `s3://cde-capstone-project/cdebite/<entity>/year=/month=/day=/` and writes one
  raw file per entity per run to our lake (`raw/s3/<entity>/...`). The guide requires the pipeline to extract from S3 itself.
- **Window:** daily mode = run date + **3-day lookback** (late-arriving partitions); backfill mode = `--start-date/--end-date`.
  Re-read rows are expected; staging dedupes on `event_id` / `ping_id` keeping the earliest `ingested_at` / `received_at`.
- Source facts: 1 file per day for Oct 1–31 2026 (~2.5k rows/day). `event_properties` is already a JSON string (kept as-is).
  `year/month/day` exist only in the path, so they're added as columns; `_source_file` added for lineage.
- No files for a window means a warning and nothing written (e.g. a run dated today on historical data).
- Dry-run backfill Oct 1–31: app_events 77,490 rows; driver_gps_pings 80,073 rows; 31/31 partitions each.
- **First real load (`initial_load`, Oct 1–31):** app_events 77,490 rows; driver_gps_pings 80,073 rows (verified by reading back).
- **Bug found:** the naming helper stripped the leading `_` from `_source_file` (it landed as `source_file`).
  Fixed: `to_snake_case` keeps one leading underscore for lineage columns. Rerunning with the same run_id overwrites
  the file (this rerun also doubles as the idempotency demo).
- README written (overview, architecture diagram in Mermaid, tools, structure, setup); kept up to date as we go.
