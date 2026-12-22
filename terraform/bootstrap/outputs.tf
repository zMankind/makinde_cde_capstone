# These values go into terraform/main/backend.tf.
output "state_bucket" {
  value = aws_s3_bucket.tf_state.bucket
}

output "region" {
  value = var.region
}
