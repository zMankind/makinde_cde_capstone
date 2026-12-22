variable "region" {
  description = "AWS region for the state bucket and lock table"
  type        = string
  default     = "eu-central-1"
}

variable "state_bucket_name" {
  description = "Globally unique name of the Terraform state bucket"
  type        = string
  default     = "cdebite-tfstate-340752803932"
}
