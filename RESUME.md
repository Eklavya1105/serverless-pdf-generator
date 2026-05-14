# Resume Points

Use any of these depending on how much space you have:

---

## Single Bullet (Descriptive)

> Designed and built a serverless PDF generation platform on AWS using Lambda (Docker), API Gateway, S3, and Terraform, with automated CI/CD via GitHub Actions, structured logging, and CloudWatch-based alerting for production observability.

---

## Multiple Bullets (Detailed)

- Built a serverless document generation API on AWS using Lambda (Docker), API Gateway, and S3 that converts HTML templates and JSON data into downloadable PDFs via presigned URLs.
- Provisioned all infrastructure using Terraform with remote state (S3 + DynamoDB locking), environment-based deployments, and least-privilege IAM policies.
- Implemented a full CI/CD pipeline with GitHub Actions — automated linting, unit testing, Docker image builds, ECR push, and zero-downtime Lambda deployments.
- Configured CloudWatch monitoring with alarms for error rates, latency thresholds, and throttling, routed to SNS for real-time alerting.
- Containerized the application using Docker to manage complex native dependencies (WeasyPrint, Cairo, Pango) for consistent builds across local and cloud environments.

---

## Skills You Can Claim From This Project

- AWS: Lambda, S3, API Gateway, ECR, IAM, CloudWatch, SNS
- IaC: Terraform (modules, remote state, workspaces, environments)
- CI/CD: GitHub Actions (multi-stage pipelines, OIDC auth, PR automation)
- Containers: Docker, ECR
- Python: boto3, Jinja2, WeasyPrint
- Practices: Least-privilege IAM, structured JSON logging, input validation, presigned URLs, lifecycle policies
