# Remote state: stored in the bootstrap bucket, locked with S3 native locking.
# Backend blocks can't use variables, so these values are literal.
terraform {
  backend "s3" {
    bucket       = "cdebite-tfstate-340752803932"
    key          = "main/terraform.tfstate"
    region       = "eu-central-1"
    encrypt      = true
    use_lockfile = true # writes main/terraform.tfstate.tflock while a run holds the lock
  }
}
