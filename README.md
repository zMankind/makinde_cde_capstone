# CDEBite Unified Data Platform

A production-style data platform for **CDEBite**, an on-demand food delivery company in Lisbon, Portugal.
It brings together transactional, clickstream/telemetry and spreadsheet data into one modelled warehouse,
so leadership can answer questions about order profitability, delivery delays and marketing performance.

> **Status:** work in progress (CDE Capstone, Cohort 3). This README is updated as each part is built.
> Items marked ✅ are built and verified; ⏳ are in progress or planned.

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
| Terraform: IAM role + Snowflake storage integration | ⚠️ blocked: course AWS user has no IAM rights (tested: AccessDenied) |
| Extraction to raw layer: Postgres (6 tables) | ✅ |
| Extraction to raw layer: S3 events (2 entities) | ✅ |
| Extraction to raw layer: Google Sheets (4 sheets) | ✅ |
| Load raw into Snowflake (Python loader, run by Airflow): 12 RAW tables | ✅ |
| dbt models and tests | ⏳ |
| Airflow orchestration (ingestion: extract → lake → Snowflake RAW) | ✅ stack + DAG running; dbt tasks to follow |
| Docker image (built locally) / pushed to Docker Hub | ✅ / ⏳ |
| CI/CD (GitHub Actions) | ⏳ |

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
        DBT["dbt build<br/>snapshot · run · test"]
    end

    subgraph LAKE["Data lake: S3 (eu-central-1)"]
        RAW["raw/&lt;source&gt;/&lt;entity&gt;/<br/>ingest_date=/run_id=/data.parquet"]
        WM["_state/watermarks/"]
    end

    subgraph DWH["Snowflake: CDEBITE database"]
        R["RAW"] --> STG["STAGING"] --> INT["INTERMEDIATE"] --> M["MARTS"]
        SNAP["SNAPSHOTS (SCD2)"]
    end

    SSM[["AWS SSM<br/>Parameter Store"]] -. credentials at runtime .-> EX
    PG --> EX
    S3SRC --> EX
    GS --> EX
    EX --> RAW
    EX <--> WM
    RAW --> LOAD --> R
    DBT --> STG
    DBT --> SNAP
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
| Transformation | **dbt** (dbt-snowflake, dbt_utils) | SQL models with lineage, tests, snapshots (SCD2) and docs as code |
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
├── airflow/                         # ⏳ DAG and alert plugin
├── dbt_cdebite/                     # ⏳ staging / intermediate / marts / snapshots / tests
├── docker/                          # ⏳ Airflow image
├── .github/workflows/               # ⏳ CI and CD
└── docs/
    ├── BUILD_LOG.md                 # step-by-step build decisions and data findings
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

Data quality findings are recorded in [docs/BUILD_LOG.md](docs/BUILD_LOG.md). One example: there are 17,327 payments
for 15,500 orders (payment retries), and 240 commission contracts for 120 restaurants (terms that change over time).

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

---

## 7. Known deviations and limitations

- **Snowflake region:** Zurich (`AWS_EU_CENTRAL_2`); the lake is in Frankfurt (`eu-central-1`), so the warehouse reads
  across regions. The brief's Frankfurt requirement applies to the AWS data.
- **IAM via Terraform:** the course AWS user has S3 and SSM rights only; `iam:CreateRole` returns AccessDenied (tested). The raw layer is therefore loaded into Snowflake by a Python loader (`write_pandas`) instead of storage integration + `COPY INTO`.
- **Terraform's Snowflake user** has `ACCOUNTADMIN`, which the storage integration needs; pipelines use the
  least-privilege `CDEBITE_TRANSFORMER` role.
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
