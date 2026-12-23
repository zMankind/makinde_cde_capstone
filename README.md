# CDEBite Unified Data Platform

A production-style data platform for **CDEBite**, an on-demand food delivery company in Lisbon, Portugal.
It brings together transactional, clickstream/telemetry and spreadsheet data into one modelled warehouse,
so leadership can answer questions about order profitability, delivery delays and marketing performance.

---

## 1. Project overview

### Background

CDEBite connects customers with restaurants and couriers across **Lisbon, Porto, Braga and Coimbra**.
As order volume grew, its data spread across disconnected tools:

| Where | What |
|---|---|
| **Supabase PostgreSQL** | Transactional records: users, restaurants, orders, order items, payments, couriers |
| **AWS S3 (Parquet, partitioned by day)** | High-volume app clickstream events and courier GPS pings |
| **Google Sheets (4 trackers)** | Promo campaigns, courier shifts and incentives, restaurant commission contracts, support refunds |

### The problem: four blind spots

1. **Order profitability:** net contribution margin per order is unknown, because payment retries, discounts,
   changing commission rates, courier pay and refunds live in separate systems.
2. **Delivery delays:** it's unclear whether late or cancelled orders come from restaurant prep, courier
   transit, shift coverage gaps or peak-hour congestion.
3. **Marketing and funnel performance:** which promo codes drive *repeat* orders, and where users drop off
   between app open and checkout.
4. **Data reliability:** messy spreadsheets, duplicate GPS/payment retries, late-arriving partitions and
   changing contract terms cause reporting discrepancies.

### The solution

An ELT platform that **extracts** every source into a raw data lake (Parquet on S3), **loads** it into
**Snowflake**, and **transforms** it with **dbt** into clean, tested, dimensional models, orchestrated end to end
by **Apache Airflow**, packaged with **Docker**, provisioned with **Terraform** and shipped through **GitHub Actions**.

### Progress

| Area | Status |
|---|---|
| Source access (Supabase via SSM, S3, Google Sheets service account) | ✅ |
| Terraform: remote state, data lake bucket, Snowflake database/schemas/warehouse/role/service user | ✅ |
| Terraform: pipeline IAM user + least-privilege policy | ✅ code + valid plan; apply gated by `enable_iam` (course AWS user is denied `iam:Create*`) |
| Extraction to raw layer: Postgres (6 tables) | ✅ |
| Extraction to raw layer: S3 events (2 entities) | ✅ |
| Extraction to raw layer: Google Sheets (4 sheets) | ✅ |
| Load raw into Snowflake (Python loader, run by Airflow): 12 RAW tables | ✅ |
| dbt: 12 staging, 4 intermediate, 11 star-schema, 4 business marts; 106 tests | ✅ `dbt build` PASS=137 |
| Airflow orchestration: extract → lake → RAW → dbt freshness → run → test | ✅ |
| Docker image with Python code, DAG and dbt (built locally) | ✅ |
| CI (ruff, sqlfluff, terraform fmt/validate) and CD (build + push to Docker Hub) | ✅ workflows in `.github/workflows/` |

---

## 2. Architecture

```mermaid
flowchart LR
    subgraph SRC["Sources"]
        PG[("Supabase<br/>PostgreSQL<br/>6 tables")]
        S3SRC[("Course S3 bucket<br/>Parquet, year/month/day<br/>app_events, gps_pings")]
        GS[("Google Sheets<br/>4 trackers")]
    end

    subgraph ORCH["Apache Airflow (Docker)"]
        EX["Python extractors<br/>postgres · s3 events · sheets"]
        LOAD["Load to Snowflake"]
        DBT["dbt<br/>freshness · run · test"]
    end

    subgraph LAKE["Data lake: S3 (eu-central-1)"]
        RAW["raw/&lt;source&gt;/&lt;entity&gt;/<br/>ingest_date=/run_id=/data.parquet"]
        WM["_state/watermarks/"]
    end

    subgraph DWH["Snowflake: CDEBITE database"]
        R["RAW"] --> STG["STAGING"] --> INT["INTERMEDIATE"] --> M["MARTS"]
    end

    SSM[["AWS SSM<br/>Parameter Store"]] -. credentials at runtime .-> EX
    PG --> EX
    S3SRC --> EX
    GS --> EX
    EX --> RAW
    EX <--> WM
    RAW --> LOAD --> R
    DBT --> STG
    M --> BI["Analytics / BI / ML"]

    subgraph PLAT["Platform"]
        TF["Terraform<br/>state in S3"]
        GH["GitHub Actions<br/>CI lint · CD build+push"]
        DH[("Docker Hub")]
    end
    TF -. provisions .-> LAKE
    TF -. provisions .-> DWH
    GH --> DH
    DH -. image .-> ORCH
```

**Flow:** extract each source → write raw Parquet with lineage metadata to the lake → load into Snowflake `RAW`
→ dbt cleans (`STAGING`), joins and enriches (`INTERMEDIATE`), and models a star schema plus one business mart per
blind spot (`MARTS`) → tests validate every layer. Airflow runs it daily with retries and failure alerts.

---

## 3. Choice of tools and technology

| Layer | Tool | Why |
|---|---|---|
| Data lake | **AWS S3** | Sources already live in AWS (Frankfurt); cheap, durable object storage; Parquet keeps types and compresses well |
| Warehouse | **Snowflake** | Separates storage and compute; XSMALL warehouse that auto-suspends after 60s keeps cost near zero; first-class dbt support |
| Extraction | **Python** (psycopg2, boto3, pyarrow, pandas, gspread) | Full control over incremental logic, idempotency and messy data; small volumes don't need Spark |
| Transformation | **dbt** (dbt-snowflake, dbt_utils) | SQL models with lineage, tests, incremental models and docs as code |
| Orchestration | **Apache Airflow** | Required by the brief; dependency graph, retries, backfills, alerting |
| Containerisation | **Docker** + Docker Hub | One reproducible image with all Python code and DAGs |
| Infrastructure as code | **Terraform** (AWS + Snowflake providers) | Every cloud resource is versioned and reproducible; state kept remotely in S3 |
| CI/CD | **GitHub Actions** | Lint on every push/PR; build and push the image on merge to `main` |
| Secrets | **AWS SSM**, `.env`, GitHub Secrets | No credentials in code or git |

### Key design decisions

- **Raw stays raw.** Extractors only normalise column *names* to snake_case; values are cleaned later in dbt.
- **Lineage metadata on every raw row:** `_loaded_at` (UTC), `_source_system`, `_run_id` (plus `_source_file` for S3).
- **Idempotent writes.** Each run writes to `raw/<source>/<entity>/ingest_date=YYYY-MM-DD/run_id=<run_id>/data.parquet`;
  a rerun overwrites its own file instead of appending duplicates.
- **Incremental Postgres loads** on `updated_at` with a watermark stored in the lake. Each run records its window, so
  a **rerun reproduces exactly the same rows**. Tables without `updated_at` (`order_items`, `couriers`) are fully reloaded.
- **Late-arriving data.** The S3 extractor processes the run date plus a **3-day lookback**; duplicates are removed in staging.
- **Fail fast, then retry.** Postgres connections use TCP keepalives, a 2-minute statement timeout and per-table retries,
  so a dropped network fails and retries instead of hanging.
- **Least privilege.**
  - **Supabase:** opened in a read-only session.
  - **Google Sheets:** read with read-only OAuth scopes.
  - **Snowflake:** pipelines use the `CDEBITE_TRANSFORMER` role, which can't create databases. The service user
    `CDEBITE_SVC` logs in with a key pair only (no password, no MFA prompt), while people keep MFA.
- **Remote Terraform state** in S3 with **native S3 locking** (`use_lockfile`), the current recommended approach
  (DynamoDB locking is deprecated since Terraform 1.10).

---

## 4. Project structure

```
.
├── README.md
├── requirements.txt                 # Python dependencies (installed into the Airflow image)
├── .env.example                     # template for local settings: placeholders only
├── extract/                         # extraction layer (raw)
│   ├── postgres_extract.py          # ✅ Supabase → lake (incremental + full loads)
│   ├── s3_events_extract.py         # ✅ course S3 → lake (daily + lookback, backfill)
│   ├── gsheets_extract.py           # ✅ Google Sheets → lake (full refresh, all text)
│   ├── check_supabase.py            # read-only connectivity check
│   ├── check_gsheets.py             # read-only connectivity check
│   └── utils/
│       ├── naming.py                # snake_case column names
│       ├── s3_writer.py             # metadata columns + idempotent Parquet writes
│       ├── watermark.py             # incremental high-water marks (rerun-safe)
│       ├── pg.py                    # read-only Postgres connection (fail fast)
│       ├── gsheets.py               # read-only Google Sheets client
│       └── ssm.py                   # secrets from AWS SSM at runtime
├── terraform/
│   ├── bootstrap/                   # ✅ state bucket (run once, local state)
│   └── main/                        # ✅ lake bucket + Snowflake objects (remote state in S3)
│       └── iam.tf                   # ✅ pipeline IAM user + least-privilege policy (gated)
├── airflow/
│   ├── dags/cdebite_pipeline.py     # ✅ the daily DAG
│   └── dags/cdebite_alert_test.py   # ✅ forced failure to prove the email alert
├── dbt_cdebite/
│   ├── macros/                      # ✅ reusable cleaning (timestamps, phones, ids) + schema naming
│   ├── models/staging/              # ✅ 12 stg_* views: types, casing, dedup, parsing + tests
│   ├── models/intermediate/         # ✅ timings, costs, funnel, GPS trips
│   └── models/marts/                # ✅ core/ (dims + facts) and business/ (one mart per blind spot)
├── docker/Dockerfile                # ✅ Airflow image (code + DAG + dbt in its own venv)
├── docker-compose.yml               # ✅ local Airflow stack (LocalExecutor)
├── scripts/dbt.sh                   # runs dbt locally with settings from .env
├── .github/workflows/               # ✅ ci.yml (lint) and cd.yml (Docker Hub)
└── docs/
    ├── BUILD_LOG.md                 # step-by-step build decisions and data findings
    ├── data_profile.md              # raw-data profiling: every grime issue + its dbt rule
    └── gsheets_data_dictionary.md   # verified Google Sheets columns
```

---

## 5. Data sources

| Source | Entity | Rows | Load type |
|---|---|---|---|
| Supabase | users / restaurants / orders / payments | 2,000 / 120 / 15,500 / 17,327 | Incremental on `updated_at` |
| Supabase | order_items / couriers | 38,754 / 150 | Full reload |
| S3 | app_events / driver_gps_pings | 77,490 / 80,073 (Oct 2026, 31 daily partitions) | Daily partition + 3-day lookback |
| Google Sheets | courier_shifts_incentives / marketing_campaigns_promos / restaurant_commission_contracts / support_refunds_disputes | 3,472 / 5 / 240 / 662 | Full refresh, all cells as text |

Data quality findings (with the dbt rule for each) are in [docs/data_profile.md](docs/data_profile.md). Examples: 17,327 payments
for 15,500 orders (retries), 832 duplicate GPS pings, 220 refunds with `#UPPERCASE` order IDs, and 29% of app events arriving in the next day's partition.

### Data model (Snowflake `MARTS`)

Star schema, joined on the source IDs:

| Type | Models |
|---|---|
| Dimensions | `dim_users`, `dim_restaurants` (with current commission rate), `dim_couriers` (with shift stats), `dim_promo`, `dim_date`, `dim_city` |
| Facts | `fct_orders` (incremental), `fct_order_items`, `fct_payments` (every attempt + `is_latest_attempt`), `fct_app_events` (incremental), `fct_delivery_performance` |
| Business marts | `mart_order_profitability` (blind spot 1), `mart_delivery_delays` (2), `mart_promo_performance` + `mart_funnel_dropoff` (3) |

Blind spot 4 (data reliability) is answered by the pipeline itself: staging rules for every grime issue, 106 dbt
tests, source freshness checks, idempotent reruns, and retries with alerts.

**Incremental facts:** `fct_orders` and `fct_app_events` MERGE on their primary key and only reprocess rows loaded
in the last 3 days (the same lookback the S3 extractor uses for late partitions).

### Business assumptions

All thresholds are dbt `vars` in `dbt_cdebite/dbt_project.yml`, so they can be changed in one place.

- **Time zone:** peaks, dates and hours use Lisbon local time.
- **Late:** placed → delivered takes more than **60 minutes**.
- **Peak hours:** 12–14h and 19–22h.
- **Slow prep:** more than 10 minutes over the restaurant's own average prep time.
- **Slow transit:** more than 30 minutes.
- **Net contribution per order** = commission (rate of the contract in force **on the order date** × subtotal)
  + delivery fee − courier cost − promo discount − approved refunds.
  - **Courier cost:** hourly rate × (restaurant accepted → delivered), plus the peak bonus on peak-hour orders. The
    rate comes from the shift covering the order, otherwise the courier's average rate.
  - **Promo discounts** are funded by the platform.
  - **Pending refunds** are reported as exposure, not cost.
  - **Cancelled orders** earn no revenue.
- **Repeat order:** the same customer places another delivered order within 30 days.

---

## 6. How to set up the project

### Prerequisites
- AWS account access (region `eu-central-1`) with S3 and SSM permissions, and the AWS CLI v2
- A Snowflake account (`ACCOUNTADMIN` for the first setup)
- A Google Cloud project with the Sheets and Drive APIs enabled
- Python 3.11 (conda or venv), Terraform ≥ 1.10, Docker

### Step 1: Clone and install
```bash
git clone https://github.com/zMankind/makinde_cde_capstone.git
cd makinde_cde_capstone
conda create -n cdebite python=3.11 -y && conda activate cdebite
pip install -r requirements.txt
```

### Step 2: Configure credentials (never committed)
1. `aws configure` (region `eu-central-1`). The Supabase credentials are read from SSM at
   `/production/supabase/database/credentials` at runtime.
2. `cp .env.example .env` and fill in the values.
3. **Google Sheets:**
   1. Copy the 4 sheets to your own Drive.
   2. Create a service account and save its JSON key as `gcp-sa-cdebite.json` in the repo root (it's gitignored).
   3. Share each sheet with the service account's email as **Viewer**.
4. **Snowflake key pair:**
   1. Create the key:
      ```bash
      mkdir -p ~/.snowflake
      openssl genrsa 2048 | openssl pkcs8 -topk8 -inform PEM -out ~/.snowflake/cdebite_rsa_key.p8 -nocrypt
      openssl rsa -in ~/.snowflake/cdebite_rsa_key.p8 -pubout -out ~/.snowflake/cdebite_rsa_key.pub
      ```
   2. As `ACCOUNTADMIN`, create the service user once:
      `CREATE USER CDEBITE_SVC TYPE=SERVICE RSA_PUBLIC_KEY='<public key body>';`
      and `GRANT ROLE ACCOUNTADMIN TO USER CDEBITE_SVC;`.
   3. Terraform then imports and manages this user.

### Step 3: Provision infrastructure
```bash
cd terraform/bootstrap && terraform init && terraform apply      # state bucket (once)
cd ../main && cp example.tfvars terraform.tfvars                 # fill in the Snowflake org/account
terraform init && terraform apply                                # lake bucket + Snowflake objects
```

### Step 4: Check connectivity (read-only)
```bash
python -m extract.check_supabase
python -m extract.check_gsheets
```

### Step 5: Run the extractors
```bash
python -m extract.postgres_extract --run-id initial_load
python -m extract.s3_events_extract --run-id initial_load --start-date 2026-10-01 --end-date 2026-10-31
python -m extract.gsheets_extract --run-id initial_load
# add --dry-run to read and count without writing
```
These CLI runs are for testing; in production Airflow runs the same functions.

### Step 6: Run the pipeline in Airflow
```bash
docker compose up -d --build        # UI at http://localhost:8080
```
1. Unpause `cdebite_pipeline`; it runs daily at midnight UTC.
2. For the first load, use **Trigger DAG w/ config** with `{"s3_start_date": "2026-10-01", "s3_end_date": "2026-10-31"}`.

The DAG runs:
```
start → [extract_postgres (6 tasks) | extract_s3_events | extract_gsheets]
      → load_raw_to_snowflake → dbt_source_freshness → dbt_run → dbt_test → end
```
- **Retries:** every task retries twice with exponential backoff.
- **Alerts:** a final failure emails `ALERT_EMAIL` through Airflow's SMTP settings. Locally, emails land in
  the Mailpit inbox at http://localhost:8025; set `SMTP_*` in `.env` to use a real mail server.
- **Reruns:** rerunning a run_id rewrites the same lake files and replaces the same RAW rows.

### Step 7: dbt locally (optional)
```bash
scripts/dbt.sh deps && scripts/dbt.sh build      # all models + tests
```

### Step 8: CI/CD
1. **CI** (`ci.yml`) runs on every push and PR: ruff, sqlfluff (Snowflake dialect), and terraform fmt/validate.
2. **CD** (`cd.yml`) runs on every push to `main`. It builds `docker/Dockerfile` and pushes
   `<user>/cdebite-airflow:<sha>` and `:latest` to Docker Hub.
3. Add these GitHub Secrets: `DOCKERHUB_USERNAME`, and `DOCKERHUB_TOKEN` (a Docker Hub access token).

---

## 7. Known deviations and limitations

- **Snowflake region:** Zurich (`AWS_EU_CENTRAL_2`); the lake is in Frankfurt (`eu-central-1`), so the warehouse reads
  across regions. The brief's Frankfurt requirement applies to the AWS data.
- **IAM via Terraform:** `terraform/main/iam.tf` defines the pipeline user and its least-privilege policy, but the
  course AWS user can't create IAM resources (`iam:CreateRole` returned AccessDenied when tested). The resources
  therefore sit behind `enable_iam = false`; with an account that allows it, run `terraform apply -var enable_iam=true`.
  For the same reason the raw layer is loaded by a Python loader (`write_pandas`) instead of a storage integration
  + `COPY INTO`, which needs an IAM role.
- **Terraform's Snowflake user** has `ACCOUNTADMIN` (it creates the database and roles); pipelines use the
  least-privilege `CDEBITE_TRANSFORMER` role.
- **Funnel:** in the source data nearly every session reaches `order_placed`, so funnel drop-off is close to zero.
  The mart is built and would show drop-off as soon as the app logs abandoned sessions.
- **Courier shifts** start between 08:00 and 19:00 (about 6 hours each) while orders arrive around the clock: only ~19% of orders fall inside their
  courier's recorded shift. We report this as a shift-gap finding and use each courier's average rate for costing.
- **Commission history:** the contracts sheet already carries `effective_from`/`effective_to`, so orders are costed
  with the rate valid on the order date without an SCD2 snapshot.
- **Historical source data** (October–November 2026): daily runs dated today find no new S3 partitions; the initial
  load uses a backfill date range.

---

## 8. Security

No secrets live in this repository:
- **Supabase credentials** come from AWS SSM at runtime.
- **Local settings** sit in a gitignored `.env`.
- **Key files** (the Google service-account JSON and the Snowflake private key) are gitignored or stored outside the repo.
- **Terraform state and `terraform.tfvars`** are gitignored; the state lives encrypted in S3.
- **CI/CD credentials** live in GitHub Secrets.
