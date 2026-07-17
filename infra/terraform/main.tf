provider "aws" {
  region = var.aws_region

  default_tags {
    tags = merge(
      {
        Project     = var.project_name
        Environment = var.environment
        ManagedBy   = "terraform"
      },
      var.tags
    )
  }
}

data "aws_availability_zones" "available" {
  state = "available"
}

data "aws_caller_identity" "current" {}

locals {
  name_prefix = "${var.project_name}-${var.environment}"
  azs         = slice(data.aws_availability_zones.available.names, 0, 2)

  public_subnet_cidrs      = ["10.50.0.0/24", "10.50.1.0/24"]
  private_app_subnet_cidrs = ["10.50.10.0/24", "10.50.11.0/24"]
  private_db_subnet_cidrs  = ["10.50.20.0/24", "10.50.21.0/24"]
}
