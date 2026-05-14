import os
import uuid
import json
from datetime import datetime
import boto3

S3_BUCKET = os.environ.get("S3_BUCKET", "pdf-generator-output")
AWS_REGION = os.environ.get("AWS_REGION", "us-east-1")
URL_EXPIRY = int(os.environ.get("URL_EXPIRY", "3600"))

s3_client = boto3.client("s3", region_name=AWS_REGION)


def validate_request(body: dict) -> list[str]:
    """Validate the incoming request body. Returns list of error messages."""
    errors = []

    if "template" not in body:
        errors.append("'template' is required")
    elif not isinstance(body["template"], str) or not body["template"].strip():
        errors.append("'template' must be a non-empty string")

    if "data" not in body:
        errors.append("'data' is required")
    elif not isinstance(body["data"], dict):
        errors.append("'data' must be an object")

    return errors


def upload_to_s3(pdf_bytes: bytes, template_name: str) -> str:
    """Upload PDF bytes to S3 and return the object key."""
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    unique_id = uuid.uuid4().hex[:8]
    key = f"generated/{template_name}/{timestamp}_{unique_id}.pdf"

    s3_client.put_object(
        Bucket=S3_BUCKET,
        Key=key,
        Body=pdf_bytes,
        ContentType="application/pdf",
    )

    return key


def generate_presigned_url(key: str) -> str:
    """Generate a presigned URL for downloading the PDF."""
    url = s3_client.generate_presigned_url(
        "get_object",
        Params={"Bucket": S3_BUCKET, "Key": key},
        ExpiresIn=URL_EXPIRY,
    )
    return url


def build_response(status_code: int, body: dict) -> dict:
    """Build API Gateway response."""
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps(body),
    }


def build_error_response(status_code: int, message: str) -> dict:
    """Build error response."""
    return build_response(status_code, {"status": "error", "message": message})
