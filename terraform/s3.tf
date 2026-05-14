resource "aws_s3_bucket" "pdf_output" {
  bucket = "${var.project_name}-output-${var.environment}-${data.aws_caller_identity.current.account_id}"
}

resource "aws_s3_bucket_lifecycle_configuration" "pdf_output" {
  bucket = aws_s3_bucket.pdf_output.id

  rule {
    id     = "expire-pdfs"
    status = "Enabled"

    expiration {
      days = 7
    }

    filter {
      prefix = "generated/"
    }
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "pdf_output" {
  bucket = aws_s3_bucket.pdf_output.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_public_access_block" "pdf_output" {
  bucket = aws_s3_bucket.pdf_output.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}
