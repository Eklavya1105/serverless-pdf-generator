import json
import logging
from pdf_generator import generate_pdf
from utils import (
    validate_request,
    upload_to_s3,
    generate_presigned_url,
    build_response,
    build_error_response,
)

logger = logging.getLogger()
logger.setLevel(logging.INFO)


def handler(event, context):
    """Lambda entry point for PDF generation."""
    logger.info(json.dumps({"event": "request_received", "path": event.get("path")}))

    path = event.get("path", "")
    method = event.get("httpMethod", "")

    if path == "/health" and method == "GET":
        return build_response(200, {"status": "healthy", "version": "1.0.0"})

    if path == "/generate" and method == "POST":
        return _handle_generate(event)

    return build_error_response(404, "Not found")


def _handle_generate(event):
    """Handle PDF generation request."""
    try:
        body = json.loads(event.get("body", "{}"))
    except json.JSONDecodeError:
        return build_error_response(400, "Invalid JSON body")

    errors = validate_request(body)
    if errors:
        return build_error_response(400, f"Validation failed: {', '.join(errors)}")

    template_name = body["template"]
    data = body["data"]

    try:
        pdf_bytes = generate_pdf(template_name, data)
    except FileNotFoundError:
        return build_error_response(400, f"Template '{template_name}' not found")
    except Exception as e:
        logger.error(json.dumps({"event": "pdf_generation_failed", "error": str(e)}))
        return build_error_response(500, "PDF generation failed")

    try:
        s3_key = upload_to_s3(pdf_bytes, template_name)
        url = generate_presigned_url(s3_key)
    except Exception as e:
        logger.error(json.dumps({"event": "s3_upload_failed", "error": str(e)}))
        return build_error_response(500, "Failed to store PDF")

    logger.info(json.dumps({"event": "pdf_generated", "template": template_name, "key": s3_key}))

    return build_response(200, {
        "status": "success",
        "url": url,
        "expires_in": 3600,
    })
