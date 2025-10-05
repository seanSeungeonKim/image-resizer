# Terraform version constraints

terraform {
  required_version = ">= 1.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    archive = {
      source  = "hashicorp/archive"
      version = "~> 2.0"
    }
  }
}

# Backend configuration (uncomment for remote state)
# terraform {
#   backend "s3" {
#     bucket = "your-terraform-state-bucket"
#     key    = "mobile-image-resizer/terraform.tfstate"
#     region = "us-east-1"
#   }
# }
