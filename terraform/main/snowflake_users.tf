# ---------- Service user (created by hand once, then imported) ----------
# Terraform needs a user to log in with before it can manage anything, so
# CDEBITE_SVC and its first public key were created manually in Snowsight.
# These import blocks bring that user under Terraform from then on.

locals {
  # Public key body without the PEM header/footer lines, as Snowflake stores it.
  svc_public_key = join("", [
    for line in split("\n", trimspace(file(pathexpand(var.snowflake_public_key_path)))) :
    line if !startswith(line, "-----")
  ])
}

import {
  to = snowflake_service_user.svc
  id = "CDEBITE_SVC"
}

resource "snowflake_service_user" "svc" {
  name                           = "CDEBITE_SVC"
  login_name                     = "CDEBITE_SVC"
  display_name                   = "CDEBITE_SVC"
  disabled                       = "false"
  default_secondary_roles_option = "ALL" # matches what Snowflake set at creation
  default_role                   = "ACCOUNTADMIN"
  default_warehouse              = "COMPUTE_WH"
  rsa_public_key                 = local.svc_public_key
  comment                        = "Programmatic user for Terraform, loader, dbt and Airflow (key-pair only)"
}

# Terraform itself needs ACCOUNTADMIN (storage integration). Pipelines use
# CDEBITE_TRANSFORMER instead (granted in snowflake.tf).
import {
  to = snowflake_grant_account_role.svc_accountadmin
  id = "\"ACCOUNTADMIN\"|USER|\"CDEBITE_SVC\""
}

resource "snowflake_grant_account_role" "svc_accountadmin" {
  role_name = "ACCOUNTADMIN"
  user_name = snowflake_service_user.svc.name
}
