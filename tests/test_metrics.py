"""
Unit tests for the /api/health and Prometheus /metrics endpoints.
"""
import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from main import app  # noqa: E402


def test_health_endpoint_preserved():
    client = TestClient(app)
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok", "service": "smart-attendance"}


def test_prometheus_metrics_endpoint_tracks_requests():
    client = TestClient(app)
    client.get("/api/health")
    client.get("/api/nonexistent-secret-probe?token=secret123")

    resp = client.get("/metrics")
    assert resp.status_code == 200
    body = resp.text

    assert "http_requests_total" in body
    assert "http_request_duration_seconds_bucket" in body
    assert 'endpoint="/api/health"' in body
    assert 'status_code="200"' in body
    assert 'endpoint="/unmatched"' in body
    assert "nonexistent-secret-probe" not in body
    assert "secret123" not in body
