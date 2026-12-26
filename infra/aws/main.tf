# Optional design for a real lake on Amazon S3. It was validated, and it was NEVER applied.
# Who reads it: a person who wants to see which permissions the design needs. No task runs it.
# What it gives: one private bucket, one policy for the loader and one for readers.
#
#   bucket <- loader policy (read, write, delete)
#          <- reader policy (gold and the release pointer, read only)

# Versions are fixed, so a new provider cannot change the meaning of this file.
terraform {
  # The oldest OpenTofu or Terraform that this file promises to support.
  required_version = ">= 1.8"
  # Only one provider is needed.
  required_providers {
    # The official provider for this cloud.
    aws = { source = "hashicorp/aws", version = "~> 6.0" }
  }
}

# Bucket names are unique in the whole world, so the name cannot have a default.
variable "bucket_name" {
  # Shown when the value is missing.
  description = "Globally unique name of the bucket that holds the lake."
  # A name is a plain text.
  type = string
}

# One bucket holds all layers, because a release points across them.
resource "aws_s3_bucket" "lake" {
  # Chosen by the person who applies it.
  bucket = var.bucket_name
}

# Sales data must never be public, whatever a later policy says.
resource "aws_s3_bucket_public_access_block" "lake" {
  # The bucket above.
  bucket = aws_s3_bucket.lake.id
  # Refuses new public access lists.
  block_public_acls = true
  # Refuses new public policies.
  block_public_policy = true
  # Ignores public access lists that already exist.
  ignore_public_acls = true
  # Limits a public policy that already exists to the own account.
  restrict_public_buckets = true
}

# Delta deletes files itself, so the bucket only removes uploads that never finished.
resource "aws_s3_bucket_lifecycle_configuration" "lake" {
  # The bucket above.
  bucket = aws_s3_bucket.lake.id
  # Old Delta versions are NOT expired here: a rule by age would delete files of the current release.
  rule {
    # The name appears in the console.
    id = "remove-unfinished-uploads"
    # Active from the start.
    status = "Enabled"
    # An empty filter means every object.
    filter {}
    # Seven days are enough to finish any load, and unfinished parts cost money.
    abort_incomplete_multipart_upload {
      # Counted from the start of the upload.
      days_after_initiation = 7
    }
  }
}

# Readers get only what was made for them.
data "aws_iam_policy_document" "reader" {
  # Reading objects.
  # Reading objects and listing them are separate permissions.
  statement {
    # No write and no delete.
    actions = ["s3:GetObject"]
    # Gold and the pointer; bronze and quarantine may hold values that nobody has checked.
    resources = ["${aws_s3_bucket.lake.arn}/gold/*", "${aws_s3_bucket.lake.arn}/release/*"]
  }
  # Delta must list its log to find the newest version.
  statement {
    # Listing works on the bucket, not on objects.
    actions = ["s3:ListBucket"]
    # The bucket itself.
    resources = [aws_s3_bucket.lake.arn]
    # Names of other layers stay hidden.
    condition {
      # Compares the beginning of the path.
      test = "StringLike"
      # The path that the reader asks for.
      variable = "s3:prefix"
      # The same two places as above.
      values = ["gold/*", "release/*"]
    }
  }
}

# The loader is the only identity that may change the lake.
data "aws_iam_policy_document" "loader" {
  # Objects of all layers.
  statement {
    # Delete is needed by clean(), not by a load.
    actions = ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"]
    # Every object in the bucket.
    resources = ["${aws_s3_bucket.lake.arn}/*"]
  }
  # The log is listed before each commit.
  statement {
    # Listing works on the bucket, not on objects.
    actions = ["s3:ListBucket"]
    # The bucket itself.
    resources = [aws_s3_bucket.lake.arn]
  }
}

# A policy can be attached to any role later, so no role is created here.
resource "aws_iam_policy" "reader" {
  # The name says what it allows.
  name = "beverage-lake-reader"
  # The document above, as JSON.
  policy = data.aws_iam_policy_document.reader.json
}

# The second policy, kept separate so nobody gets both by accident.
resource "aws_iam_policy" "loader" {
  # The name says what it allows.
  name = "beverage-lake-loader"
  # The document above, as JSON.
  policy = data.aws_iam_policy_document.loader.json
}
