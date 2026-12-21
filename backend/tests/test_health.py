"""Health endpoint + error envelope tests."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.exceptions import NotFoundError


def test_root_returns_service_info(client: TestClient) -> None:
    resp = client.get("/")
    assert resp.status_code == 200
    body = resp.json()
    assert "Cyber Threat Intelligence" in body["service"]
    assert body["docs"] == "/docs"
    assert body["api"] == "/api/v1"


def test_health_endpoint(client: TestClient) -> None:
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["version"]
    assert body["environment"] == "test"


def test_health_db_endpoint(client: TestClient) -> None:
    resp = client.get("/api/v1/health/db")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "healthy"
    assert body["latency_ms"] >= 0
    # The database URL must never leak credentials.
    assert "sqlite" in body["database"]


def test_security_headers_present(client: TestClient) -> None:
    resp = client.get("/api/v1/health")
    assert resp.headers["X-Content-Type-Options"] == "nosniff"
    assert resp.headers["X-Frame-Options"] == "DENY"
    assert resp.headers["X-Request-ID"]


def test_openapi_document_available(client: TestClient) -> None:
    resp = client.get("/openapi.json")
    assert resp.status_code == 200
    paths = resp.json()["paths"]
    assert "/api/v1/health" in paths
    assert "/api/v1/health/db" in paths


def test_app_error_envelope() -> None:
    """AppError subclasses map to the documented JSON envelope."""
    app = FastAPI()

    from app.core.exceptions import register_exception_handlers

    register_exception_handlers(app)

    @app.get("/boom")
    def boom():
        raise NotFoundError("incident INC-1 not found")

    with TestClient(app, raise_server_exceptions=False) as c:
        resp = c.get("/boom")
        assert resp.status_code == 404
        body = resp.json()
        assert body["code"] == "not_found"
        assert "INC-1" in body["detail"]
