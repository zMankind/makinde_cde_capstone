# Pipeline IAM user: read the source bucket and the Supabase SSM parameter, read/write the lake.
# Off by default (enable_iam) because the course account can't create IAM resources.
# Access keys are not created here, so they never end up in Terraform state.

data "aws_caller_identity" "current" {}

data "aws_iam_policy_document" "pipeline" {
  statement {
    sid       = "ListSourceAndLake"
    actions   = ["s3:ListBucket"]
    resources = ["arn:aws:s3:::${var.source_bucket_name}", aws_s3_bucket.lake.arn]
  }

  statement {
    sid       = "ReadSourceObjects"
    actions   = ["s3:GetObject"]
    resources = ["arn:aws:s3:::${var.source_bucket_name}/*"]
  }

  statement {
    sid       = "ReadWriteLakeObjects"
    actions   = ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"]
    resources = ["${aws_s3_bucket.lake.arn}/*"]
  }

  statement {
    sid     = "ReadSupabaseSecret"
    actions = ["ssm:GetParameter"]
    resources = [
      "arn:aws:ssm:${var.region}:${data.aws_caller_identity.current.account_id}:parameter${var.supabase_ssm_parameter}"
    ]
  }

  statement {
    sid       = "DecryptSecureString"
    actions   = ["kms:Decrypt"]
    resources = ["*"]
    condition {
      test     = "StringEquals"
      variable = "kms:ViaService"
      values   = ["ssm.${var.region}.amazonaws.com"]
    }
  }
}

resource "aws_iam_policy" "pipeline" {
  count       = var.enable_iam ? 1 : 0
  name        = "cdebite-pipeline"
  description = "Least-privilege access for the CDEBite Airflow pipeline"
  policy      = data.aws_iam_policy_document.pipeline.json
}

resource "aws_iam_user" "pipeline" {
  count = var.enable_iam ? 1 : 0
  name  = "cdebite-pipeline"
}

resource "aws_iam_user_policy_attachment" "pipeline" {
  count      = var.enable_iam ? 1 : 0
  user       = aws_iam_user.pipeline[0].name
  policy_arn = aws_iam_policy.pipeline[0].arn
}
