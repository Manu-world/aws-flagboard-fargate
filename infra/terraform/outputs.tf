output "alb_dns_name" {
  description = "Public DNS name of the Application Load Balancer"
  value       = aws_lb.main.dns_name
}

output "alb_url" {
  description = "HTTP URL for FlagBoard"
  value       = "http://${aws_lb.main.dns_name}"
}

output "ecr_repository_url" {
  description = "ECR repository URL for the FlagBoard image"
  value       = aws_ecr_repository.app.repository_url
}

output "ecs_cluster_name" {
  description = "ECS cluster name"
  value       = aws_ecs_cluster.main.name
}

output "ecs_service_name" {
  description = "ECS service name"
  value       = aws_ecs_service.app.name
}

output "github_deploy_role_arn" {
  description = "IAM role ARN for GitHub Actions OIDC deploy"
  value       = aws_iam_role.github_deploy.arn
}

output "secrets_manager_secret_arn" {
  description = "Secrets Manager secret ARN injected into the ECS task"
  value       = aws_secretsmanager_secret.app.arn
}

output "cloudwatch_log_group" {
  description = "CloudWatch log group for ECS container logs"
  value       = aws_cloudwatch_log_group.app.name
}

output "rds_endpoint" {
  description = "RDS endpoint (hostname:port) — private only"
  value       = aws_db_instance.main.endpoint
}

output "ecs_task_definition_family" {
  description = "Task definition family (use for one-off migration RunTask)"
  value       = aws_ecs_task_definition.app.family
}
