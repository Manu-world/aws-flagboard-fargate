# FlagBoard (ECS Fargate + ALB + RDS) Cost Analysis Estimate Report

## Service Overview

FlagBoard is a feature-flag API and admin UI on **ECS Fargate** behind an **Application Load Balancer**, with **RDS PostgreSQL** in isolated private data subnets. Networking uses a 3-tier VPC with a **single NAT Gateway** (explicit cost tradeoff in Terraform). CI/CD uses GitHub Actions with OIDC (no long-lived AWS keys).

## Pricing Model

- **ON DEMAND** pricing (pay-as-you-go) unless otherwise specified
- Standard service configurations without Reserved Instances or Savings Plans
- Pricing sourced from the **AWS Pricing API** for `us-east-1` (retrieved August 2026)

## Assumptions

- Region: **us-east-1** (Terraform `aws_region` default)
- Always-on portfolio/dev stack matching Terraform defaults
- ECS Fargate: **2 tasks × 0.25 vCPU × 0.5 GB** (`ecs_cpu=256`, `ecs_memory=512`, `ecs_desired_count=2`)
- **1 NAT Gateway** (not HA)
- ALB always on; light traffic ≈ **1 LCU** average
- RDS PostgreSQL 15 **db.t3.micro** Single-AZ, **20 GB gp3**, `db_multi_az=false`
- **730 hours/month**
- IAM/OIDC free; Secrets Manager **1 secret**; ECR storage under 1 GB; CloudWatch Logs light (14-day retention)

## Limitations and Exclusions

- Heavy NAT data-processing charges (only gateway hours modeled as primary)
- Second NAT Gateway or Multi-AZ RDS
- WAF, ACM custom domains, CloudFront
- Container Insights (disabled in Terraform)
- GitHub Actions runner minutes
- Free Tier year-1 credits (not assumed — shows true post-Free-Tier economics)

## Unit Pricing Details (us-east-1)

| Service | Unit | Price (API) | Source |
|---------|------|-------------|--------|
| NAT Gateway | hour | **$0.045** | AmazonEC2 `NatGateway-Hours` |
| Application Load Balancer | ALB-hour | **$0.0225** | AWSELB `LoadBalancerUsage` |
| Application Load Balancer | LCU-hour | **$0.008** | AWSELB `LCUUsage` |
| AWS Fargate (Linux) | vCPU-hour | **$0.04048** | AmazonECS `USE1-Fargate-vCPU-Hours:perCPU` |
| AWS Fargate (Linux) | GB-hour | **$0.004445** | Published Fargate memory rate (companion to vCPU SKU) |
| Amazon RDS PostgreSQL db.t3.micro Single-AZ | hour | **$0.018** | AmazonRDS Pricing API |
| RDS gp3 storage | GB-month | **~$0.115** | Standard gp3 storage (approx.) |
| Secrets Manager | secret-month | **$0.40** | Standard list price |
| Amazon ECR | GB-month | **$0.10** | Standard list price |

## Cost Calculation (monthly)

| Service | Usage | Calculation | Monthly Cost |
|---------|-------|-------------|-------------|
| NAT Gateway | 1 × 730 hrs | $0.045 × 730 | **$32.85** |
| Application Load Balancer | 730 hrs + ~1 LCU × 730 | ($0.0225 × 730) + ($0.008 × 730) | **$22.27** |
| ECS Fargate (2 tasks) | 365 vCPU-hrs + 730 GB-hrs | (365 × $0.04048) + (730 × $0.004445) | **$18.02** |
| RDS PostgreSQL db.t3.micro | 730 hrs + 20 GB gp3 | ($0.018 × 730) + (20 × $0.115) | **$15.44** |
| ECR + Secrets Manager + CloudWatch | light | ~$0.10 + $0.40 + ~$1.00 | **~$1.50** |
| **Total (always-on)** | | | **~$90/month** |

### Cost share (idle / always-on)

| Driver | Approx. share |
|--------|----------------|
| NAT Gateway | ~37% |
| ALB | ~25% |
| Fargate | ~20% |
| RDS | ~17% |
| Other | ~1% |

## Cost Scaling with Usage

| Scenario | What changes | Est. monthly |
|----------|--------------|--------------|
| Lab / destroy when idle | Nearly $0 when `terraform destroy` | **$0–5** (if left off) |
| Portfolio always-on (defaults) | Table above | **~$90** |
| Demo HA (2 NAT + Multi-AZ RDS) | +~$33 NAT + ~2× RDS instance | **~$135+** |
| Scale Fargate to 4 tasks | +~$18 compute | **~$108** |

## Key Cost Factors

1. **NAT Gateway** is the largest fixed cost — already called out in Terraform as a single-NAT tradeoff.
2. **ALB** is billed hourly even with almost no traffic.
3. **Always-on Fargate + RDS** keep a floor under the bill even at zero QPS.

## AWS Well-Architected Cost Optimization Recommendations

### Immediate

- Destroy the stack when not demoing (`terraform destroy`) — NAT + ALB dominate idle spend
- Keep `db_multi_az=false` and single NAT (already defaults)
- Set `ecs_desired_count=1` for personal demos if HA is not required

### Best practices

- Add VPC interface/gateway endpoints for ECR, Secrets Manager, and CloudWatch Logs to cut NAT data charges
- Enable AWS Budgets / Cost Anomaly Detection (e.g. alert at $100/month)
- Consider Fargate Spot for non-critical environments
- Monitor ALB LCU metrics and right-size desired task count

## Data Sources

- AWS Pricing API via MCP (`get_pricing`) for AmazonEC2 (NAT), AWSELB, AmazonECS (Fargate vCPU), AmazonRDS
- Terraform defaults in `infra/terraform/variables.tf` and `network.tf` / `ecs.tf` / `data.tf`
- Attempted retrieval methods: Terraform project analysis + Pricing API filters (success)

## Disclaimer

Estimates only. Actual bills vary with traffic, NAT data processing, log ingestion, backups, and account Free Tier eligibility. Validate with the AWS Pricing Calculator before production commitments.
