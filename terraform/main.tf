provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project     = "pdf-generator"
      Environment = var.environment
      ManagedBy   = "terraform"
    }
  }
}

data "aws_caller_identity" "current" {}
data "aws_region" "current" {}
