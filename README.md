# Serverless PDF Generation Platform

A production-grade serverless platform that generates PDFs from HTML templates and JSON data, built on AWS.

## Architecture

```mermaid
graph TD
    A[User Request] --> B[API Gateway]
    B --> C[Lambda - Docker Container]
    C --> D[Generate PDF]
    D --> E[Store in S3]
    E --> F[Return Presigned URL]

    G[GitHub Push] --> H[GitHub Actions]
    H --> I[Lint + Test]
    I --> J[Build Docker Image]
    J --> K[Push to ECR]
    K --> L[Terraform Apply]
    L --> M[Deploy Infrastructure]

    N[CloudWatch] --> O[Metrics + Alarms]
    O --> P[SNS Notifications]
```

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Compute | AWS Lambda (Docker) |
| Storage | S3 |
| API | API Gateway (REST) |
| IaC | Terraform |
| CI/CD | GitHub Actions |
| Monitoring | CloudWatch + SNS |
| Language | Python 3.11 |
| PDF Engine | WeasyPrint |

## API Usage

### Generate PDF

```bash
curl -X POST https://<api-id>.execute-api.<region>.amazonaws.com/prod/generate \
  -H "Content-Type: application/json" \
  -d '{
    "template": "invoice",
    "data": {
      "company": "Acme Corp",
      "items": [
        {"name": "Widget", "qty": 5, "price": 9.99}
      ],
      "total": 49.95
    }
  }'
```

**Response:**
```json
{
  "status": "success",
  "url": "https://s3.amazonaws.com/...",
  "expires_in": 3600
}
```

### Health Check

```bash
curl https://<api-id>.execute-api.<region>.amazonaws.com/prod/health
```

## Project Structure

```
├── src/
│   ├── handler.py          # Lambda entry point
│   ├── pdf_generator.py    # PDF generation logic
│   └── utils.py            # Helpers (validation, S3, responses)
├── templates/
│   └── invoice.html        # HTML template
├── terraform/
│   ├── main.tf
│   ├── variables.tf
│   ├── outputs.tf
│   ├── lambda.tf
│   ├── api_gateway.tf
│   ├── s3.tf
│   ├── iam.tf
│   ├── monitoring.tf
│   └── backend.tf
├── tests/
│   └── test_handler.py
├── .github/workflows/
│   └── deploy.yml
├── Dockerfile
└── requirements.txt
```

## Decisions & Tradeoffs

| Decision | Rationale |
|----------|-----------|
| WeasyPrint over PDFlib | Free, HTML/CSS based, easier templating |
| Docker Lambda over zip | Complex native dependencies (WeasyPrint needs system libs) |
| Presigned URLs over direct download | Reduces Lambda execution time, offloads to S3 |
| Terraform over CloudFormation | Multi-cloud portable, better state management |
| Remote state in S3 | Team collaboration, state locking with DynamoDB |

## Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Run tests
pytest tests/ -v

# Build Docker image locally
docker build -t pdf-generator .

# Test locally
docker run -p 9000:8080 pdf-generator
curl -X POST http://localhost:9000/2015-03-31/functions/function/invocations \
  -d '{"body": "{\"template\":\"invoice\",\"data\":{\"company\":\"Test\"}}"}'
```

## Deployment

```bash
# Initialize Terraform
cd terraform
terraform init

# Plan changes
terraform plan -var-file=environments/prod.tfvars

# Apply
terraform apply -var-file=environments/prod.tfvars
```

## Environment Strategy

- `dev` — development/testing
- `prod` — production

Managed via Terraform workspaces and separate `.tfvars` files.
