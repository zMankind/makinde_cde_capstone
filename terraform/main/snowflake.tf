# ---------- Compute ----------
resource "snowflake_warehouse" "cdebite" {
  name                = "CDEBITE_WH"
  warehouse_size      = "XSMALL"
  auto_suspend        = 60 # seconds idle before it stops billing
  auto_resume         = true
  initially_suspended = true
  comment             = "CDEBite pipeline: loads, dbt, ad-hoc"
}

# ---------- Storage ----------
resource "snowflake_database" "cdebite" {
  name    = "CDEBITE"
  comment = "CDEBite unified data platform"
}

resource "snowflake_schema" "layers" {
  for_each = var.snowflake_schemas
  database = snowflake_database.cdebite.name
  name     = each.value
}

# ---------- Access: least-privilege role for loader, dbt and Airflow ----------
resource "snowflake_account_role" "transformer" {
  name    = "CDEBITE_TRANSFORMER"
  comment = "Loads RAW and builds STAGING/INTERMEDIATE/MARTS/SNAPSHOTS. No account-level admin rights."
}

# Role hierarchy best practice: custom roles roll up to SYSADMIN so admins can
# see and manage everything the role creates.
resource "snowflake_grant_account_role" "transformer_to_sysadmin" {
  role_name        = snowflake_account_role.transformer.name
  parent_role_name = "SYSADMIN"
}

resource "snowflake_grant_account_role" "transformer_to_svc" {
  role_name = snowflake_account_role.transformer.name
  user_name = var.snowflake_user
}

resource "snowflake_grant_privileges_to_account_role" "warehouse_usage" {
  account_role_name = snowflake_account_role.transformer.name
  privileges        = ["USAGE", "OPERATE"]
  on_account_object {
    object_type = "WAREHOUSE"
    object_name = snowflake_warehouse.cdebite.name
  }
}

resource "snowflake_grant_privileges_to_account_role" "database_usage" {
  account_role_name = snowflake_account_role.transformer.name
  privileges        = ["USAGE"]
  on_account_object {
    object_type = "DATABASE"
    object_name = snowflake_database.cdebite.name
  }
}

# Per schema: use it and create objects in it. Objects the role creates are
# owned by the role, so it can also replace/drop them (what dbt needs).
resource "snowflake_grant_privileges_to_account_role" "schema_rights" {
  for_each          = snowflake_schema.layers
  account_role_name = snowflake_account_role.transformer.name
  privileges        = ["USAGE", "CREATE TABLE", "CREATE VIEW", "CREATE STAGE", "CREATE FILE FORMAT"]
  on_schema {
    schema_name = each.value.fully_qualified_name
  }
}
