output "lake_bucket" {
  description = "Data lake bucket name (set LAKE_BUCKET in .env to this)"
  value       = aws_s3_bucket.lake.bucket
}

output "lake_bucket_arn" {
  value = aws_s3_bucket.lake.arn
}

output "snowflake_database" {
  value = snowflake_database.cdebite.name
}

output "snowflake_warehouse" {
  value = snowflake_warehouse.cdebite.name
}

output "snowflake_role" {
  value = snowflake_account_role.transformer.name
}

output "pipeline_policy_json" {
  description = "Least-privilege policy for the pipeline (rendered even when enable_iam = false)"
  value       = data.aws_iam_policy_document.pipeline.json
}
