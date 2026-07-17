variable "aws_region" {
  description = "AWS region for all resources"
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Short name used for resource naming and tags"
  type        = string
  default     = "flagboard"
}

variable "environment" {
  description = "Deployment environment (dev, staging, prod)"
  type        = string
  default     = "dev"
}

variable "vpc_cidr" {
  description = "CIDR block for the VPC"
  type        = string
  default     = "10.50.0.0/16"
}

variable "app_port" {
  description = "Container port (ALB target group forwards here)"
  type        = number
  default     = 8000
}

variable "ecs_cpu" {
  description = "Fargate task CPU units"
  type        = number
  default     = 256
}

variable "ecs_memory" {
  description = "Fargate task memory (MiB)"
  type        = number
  default     = 512
}

variable "ecs_desired_count" {
  description = "Desired number of Fargate tasks"
  type        = number
  default     = 2
}

variable "container_image_tag" {
  description = "ECR image tag for the ECS task definition"
  type        = string
  default     = "latest"
}

variable "db_name" {
  type    = string
  default = "flagboard"
}

variable "db_username" {
  type    = string
  default = "flagboard"
}

variable "db_instance_class" {
  type    = string
  default = "db.t3.micro"
}

variable "db_multi_az" {
  description = "Enable RDS Multi-AZ (false by default for cost; flip for HA)"
  type        = bool
  default     = false
}

variable "github_org" {
  description = "GitHub org or user that owns the repo (OIDC trust)"
  type        = string
  default     = "Manu-world"
}

variable "github_repo" {
  description = "GitHub repository name (OIDC trust)"
  type        = string
  default     = "aws-flagboard-fargate"
}

variable "create_github_oidc_provider" {
  description = "Create the account-level GitHub OIDC provider. Set false if another stack (e.g. StatusPage) already created it."
  type        = bool
  default     = true
}

variable "tags" {
  description = "Additional tags applied to all taggable resources"
  type        = map(string)
  default     = {}
}

variable "seed_admin_email" {
  description = "Admin email written into Secrets Manager"
  type        = string
  default     = "admin@example.com"
  sensitive   = true
}

variable "seed_admin_password" {
  description = "Admin password written into Secrets Manager"
  type        = string
  default     = "ChangeMeStrongPassword1!"
  sensitive   = true
}
