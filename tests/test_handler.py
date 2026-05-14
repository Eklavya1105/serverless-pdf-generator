import json
import os
import sys
import pytest
from unittest.mock import patch, MagicMock

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

os.environ["S3_BUCKET"] = "test-bucket"
os.environ["TEMPLATES_DIR"] = os.path.join(os.path.dirname(__file__), "..", "templates")


class TestHandler:
    def _make_event(self, path="/generate", method="POST", body=None):
        event = {"path": path, "httpMethod": method}
        if body:
            event["body"] = json.dumps(body)
        return event

    def test_health_endpoint(self):
        from handler import handler

        event = self._make_event(path="/health", method="GET")
        response = handler(event, None)

        assert response["statusCode"] == 200
        body = json.loads(response["body"])
        assert body["status"] == "healthy"

    def test_not_found(self):
        from handler import handler

        event = self._make_event(path="/unknown", method="GET")
        response = handler(event, None)

        assert response["statusCode"] == 404

    def test_generate_missing_template(self):
        from handler import handler

        event = self._make_event(body={"data": {"key": "value"}})
        response = handler(event, None)

        assert response["statusCode"] == 400
        body = json.loads(response["body"])
        assert "template" in body["message"]

    def test_generate_missing_data(self):
        from handler import handler

        event = self._make_event(body={"template": "invoice"})
        response = handler(event, None)

        assert response["statusCode"] == 400
        body = json.loads(response["body"])
        assert "data" in body["message"]

    def test_generate_invalid_json(self):
        from handler import handler

        event = {"path": "/generate", "httpMethod": "POST", "body": "not json"}
        response = handler(event, None)

        assert response["statusCode"] == 400

    def test_generate_invalid_template_type(self):
        from handler import handler

        event = self._make_event(body={"template": 123, "data": {}})
        response = handler(event, None)

        assert response["statusCode"] == 400

    @patch("handler.upload_to_s3")
    @patch("handler.generate_presigned_url")
    @patch("handler.generate_pdf")
    def test_generate_success(self, mock_pdf, mock_url, mock_upload):
        from handler import handler

        mock_pdf.return_value = b"%PDF-fake"
        mock_upload.return_value = "generated/invoice/test.pdf"
        mock_url.return_value = "https://s3.amazonaws.com/test-bucket/test.pdf"

        event = self._make_event(body={
            "template": "invoice",
            "data": {"company": "Test Corp", "items": [], "total": 0}
        })
        response = handler(event, None)

        assert response["statusCode"] == 200
        body = json.loads(response["body"])
        assert body["status"] == "success"
        assert "url" in body

    @patch("handler.generate_pdf")
    def test_generate_template_not_found(self, mock_pdf):
        from handler import handler

        mock_pdf.side_effect = FileNotFoundError("not found")

        event = self._make_event(body={"template": "nonexistent", "data": {}})
        response = handler(event, None)

        assert response["statusCode"] == 400


class TestValidation:
    def test_valid_request(self):
        from utils import validate_request

        errors = validate_request({"template": "invoice", "data": {"key": "val"}})
        assert errors == []

    def test_empty_template(self):
        from utils import validate_request

        errors = validate_request({"template": "", "data": {}})
        assert len(errors) > 0

    def test_data_not_dict(self):
        from utils import validate_request

        errors = validate_request({"template": "invoice", "data": "string"})
        assert len(errors) > 0
