from fastapi.testclient import TestClient
from prometheus_client import REGISTRY

from app.main import app

client = TestClient(app)


def test_request_metrics():
    labels = {"method": "GET", "route": "/test", "status_code": "200"}
    before = REGISTRY.get_sample_value("http_requests_total", labels) or 0
    duration_before = (
        REGISTRY.get_sample_value("http_request_duration_seconds_count", labels) or 0
    )
    assert client.get("/test").status_code == 200
    assert REGISTRY.get_sample_value("http_requests_total", labels) == before + 1
    assert (
        REGISTRY.get_sample_value("http_request_duration_seconds_count", labels)
        == duration_before + 1
    )
    response = client.get("/metrics/")
    assert response.status_code == 200
    assert "http_request_duration_seconds_bucket" in response.text
    assert "http_requests_total" in response.text
