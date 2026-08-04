# FlagBoard — Feature Flags on ECS Fargate

Resume-grade **ECS Fargate** portfolio stack: FastAPI feature-flag service with dual auth, private tasks behind an ALB, RDS Postgres, Secrets Manager, and GitHub Actions OIDC CI/CD (no long-lived AWS keys).

Sibling to [StatusPage](https://github.com/Manu-world/aws-statuspage-infra) (ASG/EC2) — same delivery bar, different compute pattern.

## Docs

| Document | Description |
|----------|-------------|
| [Architecture diagram (draw.io)](docs/flagboard-architecture.drawio) | VPC 3-tier reference diagram (ALB → ECS Fargate → RDS) |
| [Cost analysis report](docs/cost-analysis-report.md) | Always-on us-east-1 estimate (~$90/mo) with Pricing API unit rates |

## Architecture

```mermaid
flowchart TB
  subgraph gh [GitHub]
    CI[CI: lint test alembic]
    CD[CD main: docker build push]
  end

  subgraph aws [AWS]
    OIDC[OIDC deploy role]
    ECR[ECR image]
    ALB[ALB public]
    ECS[ECS Fargate x2 private-app]
    RDS[RDS Postgres private-data]
    SM[Secrets Manager]
    CW[CloudWatch Logs]
  end

  CI --> CD
  CD -->|OIDC| OIDC
  CD -->|push| ECR
  CD -->|UpdateService| ECS
  ALB -->|/health :8000| ECS
  ECS --> RDS
  ECS -->|task secrets| SM
  ECS --> CW
  ECR --> ECS
```

### Dual auth

| Client | Auth | Use |
|--------|------|-----|
| Browser admin UI | JWT httpOnly cookie (`flagboard_token`, 8h) | CRUD flags/envs, toggles, audit |
| App / SDK | `X-API-Key` → sha256 hash lookup | `GET /api/v1/evaluate` |

API keys are hashed at rest; plaintext is printed **once** at seed.

## Local development

```bash
cp .env.example .env
docker compose up --build
```

- App: http://localhost:8001 (host maps container `:8000` → `:8001` to avoid local port clashes)  
- Login: http://localhost:8001/login (defaults from `.env`)  
- Postgres published on host port **5433** (avoids clash with StatusPage on 5432)

On first start, compose runs `alembic upgrade head`, then `python -m flagboard.seed`. Watch logs for `api_keys_once` — store those keys; they are not recoverable from the DB.

### Smoke checks

```bash
curl -sf http://localhost:8001/health

# Admin login + toggle (cookie jar)
curl -sf -c /tmp/fb -H 'Content-Type: application/json' \
  -d '{"email":"admin@example.com","password":"ChangeMeStrongPassword1!"}' \
  http://localhost:8001/api/v1/auth/login

curl -sf -b /tmp/fb -X PATCH -H 'Content-Type: application/json' \
  -d '{"enabled":true,"rollout_percentage":100}' \
  http://localhost:8001/api/v1/flags/dark-mode/environments/dev

curl -sf -b /tmp/fb 'http://localhost:8001/api/v1/audit-log?flag_key=dark-mode'

# Evaluate with a seeded API key from compose logs
curl -sf -H "X-API-Key: <dev-key-from-seed>" http://localhost:8001/api/v1/evaluate
```

### App layout

- `app/flagboard/` — FastAPI app, models, auth, static admin UI  
- `app/alembic/` — migrations  
- `Dockerfile` — multi-stage, non-root, port 8000  
- `infra/terraform/` — VPC, ALB, ECS Fargate, ECR, RDS, Secrets, OIDC  

## Migrations on ECS

Migrations are **not** in the container `ENTRYPOINT` (avoids multi-task races on deploy).

Run a one-off task with the same image after the first image is in ECR:

```bash
CLUSTER=$(terraform -chdir=infra/terraform output -raw ecs_cluster_name)
SERVICE=$(terraform -chdir=infra/terraform output -raw ecs_service_name)
FAMILY=$(terraform -chdir=infra/terraform output -raw ecs_task_definition_family)

# Inspect the running service network config, then:
aws ecs run-task \
  --cluster "$CLUSTER" \
  --launch-type FARGATE \
  --task-definition "$FAMILY" \
  --network-configuration "awsvpcConfiguration={subnets=[subnet-aaa,subnet-bbb],securityGroups=[sg-app],assignPublicIp=DISABLED}" \
  --overrides '{"containerOverrides":[{"name":"flagboard","command":["alembic","upgrade","head"]}]}'

# Optional seed (prints API keys to CloudWatch once):
# ... command: ["python","-m","flagboard.seed"]
```

## Terraform

```bash
cd infra/terraform
cp terraform.tfvars.example terraform.tfvars   # edit if needed
terraform init
terraform validate
terraform plan
# terraform apply   # you run this
```

**Outputs to wire into GitHub Environment `production`:**

| Output | GitHub |
|--------|--------|
| `github_deploy_role_arn` | secret `AWS_DEPLOY_ROLE_ARN` |
| `ecr_repository_url` | var `ECR_REPOSITORY_URL` |
| `ecs_cluster_name` | var `ECS_CLUSTER_NAME` |
| `ecs_service_name` | var `ECS_SERVICE_NAME` |
| (optional) | var `AWS_REGION` |

If this AWS account already has a GitHub OIDC provider (e.g. from StatusPage), set `create_github_oidc_provider = false` in `terraform.tfvars`. Default is `true` for a greenfield account.

## CI/CD

- **CI** (`dev` / PRs): ruff, pytest, alembic upgrade + check, terraform fmt/validate  
- **CD** (`main`): OIDC → build/push `:git-sha` + `:latest` to ECR → `ecs update-service --force-new-deployment`  
  Guarded until production env secrets/vars are set.

## Manual steps after `terraform apply`

1. `terraform apply`  
2. Wire GitHub Environment `production` (role + ECR + cluster/service)  
3. First successful CD (or manual `docker push`) so ECR has an image  
4. One-off ECS task: `alembic upgrade head` (+ seed if needed)  
5. Open ALB URL → `/login`  
6. Optional later: ACM/HTTPS + `COOKIE_SECURE=true`  

## API surface (admin)

- `GET /health` — DB probe, 200/503  
- `POST /api/v1/auth/login` · `POST /api/v1/auth/logout` · `GET /api/v1/auth/me`  
- `GET|POST /api/v1/flags` · `GET /api/v1/flags/{key}/states`  
- `PATCH /api/v1/flags/{flag}/environments/{env}` — state + audit in one transaction  
- `GET|POST /api/v1/environments`  
- `GET /api/v1/audit-log`  
- `GET /api/v1/evaluate` — `X-API-Key`  

## License

MIT (portfolio demo).
