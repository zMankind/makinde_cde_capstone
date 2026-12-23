# ---------- Pipeline identity (least privilege) ----------
# What the Airflow pipeline needs on AWS, and nothing more:
#   * read the course source bucket (app events, GPS pings)
#   * read the one SSM parameter with the Supabase credentials
#   * read/write our own lake bucket (raw files + watermark state)
#
# Gated by var.enable_iam because the course account denies iam:CreateUser/CreatePolicy
# to our IAM user. With an account that allows it: terraform apply -var enable_iam=true
# Access keys are deliberately NOT created here (they would be stored in Terraform state);
# create them once in the console/CLI and keep them in the local AWS profile.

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
