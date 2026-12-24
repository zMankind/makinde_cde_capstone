# State bucket for terraform/main. Run once; this config keeps its own state locally.
# Locking uses S3 lockfiles (use_lockfile) instead of a DynamoDB table.

terraform {
  required_version = ">= 1.6"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 5.0"
    }
  }
}

provider "aws" {
  region = var.region
  default_tags {
    tags = {
      project    = "cdebite"
      managed_by = "terraform"
      stack      = "bootstrap"
    }
  }
}

# State bucket
resource "aws_s3_bucket" "tf_state" {
  bucket = var.state_bucket_name

  # Guard against accidentally destroying every environment's state.
  lifecycle {
    prevent_destroy = true
  }
}

# Versioning: every state write keeps the previous version, so a corrupted
# or bad state can be rolled back.
resource "aws_s3_bucket_versioning" "tf_state" {
  bucket = aws_s3_bucket.tf_state.id
  versioning_configuration {
    status = "Enabled"
  }
}

# Encryption at rest: state files can contain secrets in plain text.
resource "aws_s3_bucket_server_side_encryption_configuration" "tf_state" {
  bucket = aws_s3_bucket.tf_state.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

# Never publicly readable.
resource "aws_s3_bucket_public_access_block" "tf_state" {
  bucket                  = aws_s3_bucket.tf_state.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}
