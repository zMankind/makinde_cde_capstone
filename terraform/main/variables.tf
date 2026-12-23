variable "region" {
  description = "AWS region for all resources"
  type        = string
  default     = "eu-central-1"
}

variable "lake_bucket_name" {
  description = "Globally unique name of the data lake bucket (raw layer lives under raw/)"
  type        = string
  default     = "cdebite-lake-340752803932"
}

variable "source_bucket_name" {
  description = "Course-provided source bucket (read-only for us; not managed here)"
  type        = string
  default     = "cde-capstone-project"
}

# ---------- Snowflake ----------
# Values come from terraform.tfvars (gitignored); see example.tfvars.
variable "snowflake_organization_name" {
  description = "First part of the account identifier (ORG-ACCOUNT)"
  type        = string
}

variable "snowflake_account_name" {
  description = "Second part of the account identifier (ORG-ACCOUNT)"
  type        = string
}

variable "snowflake_user" {
  description = "Service user Terraform logs in as"
  type        = string
  default     = "CDEBITE_SVC"
}

variable "snowflake_private_key_path" {
  description = "Path to the RSA private key for the service user (never committed)"
  type        = string
  default     = "~/.snowflake/cdebite_rsa_key.p8"
}

variable "snowflake_schemas" {
  description = "Medallion-style layers inside the CDEBITE database"
  type        = set(string)
  default     = ["RAW", "STAGING", "INTERMEDIATE", "MARTS", "SNAPSHOTS"]
}

variable "snowflake_public_key_path" {
  description = "Path to the service user's RSA public key (safe to share; set on the user)"
  type        = string
  default     = "~/.snowflake/cdebite_rsa_key.pub"
}

# ---------- IAM ----------
variable "enable_iam" {
  description = "Create the pipeline IAM user/policy. Off by default: the course account denies iam:Create* to our user."
  type        = bool
  default     = false
}

variable "supabase_ssm_parameter" {
  description = "SSM parameter holding the Supabase credentials (read at runtime by the extractor)"
  type        = string
  default     = "/production/supabase/database/credentials"
}
