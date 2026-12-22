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
