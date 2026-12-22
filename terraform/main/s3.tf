# ---------- Data lake bucket ----------
# Raw extracts land under raw/<source>/<entity>/ingest_date=.../run_id=.../data.parquet
resource "aws_s3_bucket" "lake" {
  bucket = var.lake_bucket_name
}

# Versioning: an accidental overwrite or delete of a raw file can be undone.
resource "aws_s3_bucket_versioning" "lake" {
  bucket = aws_s3_bucket.lake.id
  versioning_configuration {
    status = "Enabled"
  }
}

# Encryption at rest (SSE-S3).
resource "aws_s3_bucket_server_side_encryption_configuration" "lake" {
  bucket = aws_s3_bucket.lake.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

# Customer data (emails, phones, GPS): never public.
resource "aws_s3_bucket_public_access_block" "lake" {
  bucket                  = aws_s3_bucket.lake.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# Versioning keeps every old copy forever; expire superseded versions after
# 30 days so reruns don't grow storage cost without bound.
resource "aws_s3_bucket_lifecycle_configuration" "lake" {
  bucket = aws_s3_bucket.lake.id
  rule {
    id     = "expire-noncurrent-versions"
    status = "Enabled"
    filter {}
    noncurrent_version_expiration {
      noncurrent_days = 30
    }
  }
}
