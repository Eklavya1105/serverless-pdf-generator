# Architecture Deep Dive

## System Overview

This platform accepts a template name and JSON data via REST API, generates a PDF using server-side rendering, stores it in S3, and returns a time-limited download URL.

```
┌─────────────┐       ┌──────────────┐       ┌─────────────────────────┐
│   Client    │──────▶│ API Gateway  │──────▶│  Lambda (Docker)        │
│  (curl/app) │       │  (HTTP API)  │       │                         │
└─────────────┘       └──────────────┘       │  1. Validate input      │
                                             │  2. Load HTML template  │
                                             │  3. Render with Jinja2  │
                                             │  4. Convert to PDF      │
                                             │  5. Upload to S3        │
                                             │  6. Generate presigned  │
                                             │     URL                 │
                                             └────────────┬────────────┘
                                                          │
                                                          ▼
                                             ┌─────────────────────────┐
                                             │  S3 Bucket              │
                                             │  - SSE-AES256 encrypted │
                                             │  - 7-day lifecycle      │
                                             │  - Public access blocked│
                                             └─────────────────────────┘
```

## Component Design

### Lambda Function (Docker-based)

**Why Docker over ZIP deployment?**

WeasyPrint requires system-level libraries (Pango, Cairo, GDK-Pixbuf) that can't be bundled in a standard Lambda ZIP. Docker packaging solves this by including all native dependencies in the container image.

**Cold start mitigation:**
- Memory set to 512MB (dev) / 1024MB (prod) — higher memory = more CPU = faster cold starts
- Image is kept minimal — only required system libs are installed
- Single responsibility — the function does one thing well

### API Gateway (HTTP API)

Chose HTTP API over REST API because:
- Lower latency (~60% faster)
- Lower cost (~70% cheaper)
- Built-in CORS support
- Sufficient for this use case (no need for request validation, caching, or usage plans at the gateway level)

### S3 Storage Strategy

```
s3://pdf-generator-output-{env}-{account-id}/
└── generated/
    └── {template_name}/
        └── {timestamp}_{uuid}.pdf
```

- **Lifecycle policy**: Objects expire after 7 days — PDFs are transient, not permanent storage
- **Presigned URLs**: Expire in 1 hour — client downloads directly from S3, reducing Lambda execution time
- **Encryption**: Server-side AES-256
- **Public access**: Fully blocked at bucket level

### Request Flow

```
1. Client POST /generate
   Body: { "template": "invoice", "data": {...} }

2. API Gateway → Lambda (AWS_PROXY integration)

3. Lambda:
   a. Parse and validate request body
   b. Load Jinja2 template from /var/task/templates/
   c. Render HTML with provided data
   d. WeasyPrint converts HTML → PDF bytes
   e. Upload PDF to S3 with unique key
   f. Generate presigned GET URL (1hr expiry)
   g. Return URL to client

4. Client downloads PDF directly from S3 using presigned URL
```

## Infrastructure Design

### State Management

```
┌──────────────────┐     ┌─────────────────┐
│  S3 Bucket       │     │  DynamoDB Table  │
│  (tfstate file)  │     │  (state locking) │
└──────────────────┘     └─────────────────┘
```

- Remote state in S3 enables team collaboration
- DynamoDB lock prevents concurrent modifications
- State is encrypted at rest

### Environment Isolation

```
terraform/
├── environments/
│   ├── dev.tfvars      # Lower memory, shorter log retention
│   └── prod.tfvars     # Higher memory, longer retention, alerts
```

Same Terraform code, different configurations. No code duplication between environments.

### IAM — Least Privilege

The Lambda role has exactly two permissions:
1. **CloudWatch Logs** — write logs (scoped to its own log group)
2. **S3** — PutObject and GetObject (scoped to the output bucket only)

No wildcard permissions. No admin access. No cross-service access beyond what's needed.

### Monitoring Strategy

| Alarm | Threshold | Why |
|-------|-----------|-----|
| Lambda Errors | > 5 in 5 min | Catch bugs or dependency failures early |
| Lambda Duration | > 80% of timeout | Warn before functions start timing out |
| Lambda Throttles | > 0 | Indicates concurrency limits being hit |
| API 5xx Errors | > 10 in 5 min | Backend is failing for users |

All alarms route to SNS → email. Can be extended to Slack, PagerDuty, etc.

## CI/CD Pipeline

```
┌─────────┐     ┌──────┐     ┌───────────────┐     ┌──────────────┐
│  Push   │────▶│ Lint │────▶│  Unit Tests   │────▶│ Build Docker │
└─────────┘     └──────┘     └───────────────┘     └──────┬───────┘
                                                           │
                                                           ▼
                                                   ┌──────────────┐
                                                   │  Push to ECR │
                                                   └──────┬───────┘
                                                          │
                                                          ▼
                                                   ┌──────────────┐
                                                   │  Terraform   │
                                                   │  Apply       │
                                                   └──────┬───────┘
                                                          │
                                                          ▼
                                                   ┌──────────────┐
                                                   │ Update Lambda│
                                                   └──────────────┘
```

**On Pull Request:**
- Lint + Test + Terraform Plan (posted as PR comment)
- No deployment — safe to review

**On Merge to Main:**
- Full pipeline: lint → test → build → push → deploy
- Zero-downtime: Lambda image URI is updated atomically

### Security in CI/CD

- Uses OIDC (OpenID Connect) for AWS authentication — no long-lived credentials stored in GitHub
- ECR image scanning on push — catches known CVEs in dependencies
- Terraform plan on PRs — reviewers see exactly what infrastructure changes

## Error Handling

| Scenario | HTTP Code | Response |
|----------|-----------|----------|
| Invalid JSON body | 400 | `{"status": "error", "message": "Invalid JSON body"}` |
| Missing required fields | 400 | `{"status": "error", "message": "Validation failed: ..."}` |
| Template not found | 400 | `{"status": "error", "message": "Template 'x' not found"}` |
| PDF generation failure | 500 | `{"status": "error", "message": "PDF generation failed"}` |
| S3 upload failure | 500 | `{"status": "error", "message": "Failed to store PDF"}` |

All errors are logged as structured JSON for easy CloudWatch Insights querying.

## Tradeoffs & Alternatives Considered

| Decision | Alternative | Why I Chose This |
|----------|-------------|------------------|
| WeasyPrint | Puppeteer/Chromium | Lighter weight, no headless browser needed, pure Python |
| Presigned URLs | Return PDF bytes directly | Reduces Lambda memory/duration, offloads bandwidth to S3 |
| HTTP API | REST API | Cheaper, faster, sufficient for this use case |
| Single Lambda | Step Functions | Overkill for a synchronous single-step operation |
| 7-day expiry on S3 | Permanent storage | PDFs are regenerable, saves storage cost |
| Jinja2 templates | Hardcoded HTML | Separation of concerns, easy to add new templates |

## Scaling Considerations

- **Lambda concurrency**: Default 1000 concurrent executions per region. Can request increase.
- **S3**: Virtually unlimited storage and throughput.
- **API Gateway**: 10,000 requests/second default. Auto-scales.
- **Cold starts**: ~2-3s for Docker Lambda. Acceptable for document generation (not real-time).
- **If latency matters**: Add provisioned concurrency for warm starts.

## Future Enhancements

- Add template upload endpoint (store custom templates in S3)
- Async generation via SQS for large/batch PDFs
- CloudFront CDN in front of S3 for faster downloads
- API key authentication via API Gateway usage plans
- PDF metadata injection (author, title, creation date)
