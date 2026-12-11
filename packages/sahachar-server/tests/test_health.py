"""The server answers on its versioned API and describes itself in OpenAPI (ADR 0007)."""

from fastapi.testclient import TestClient

import sahachar
from sahachar_server.app import create_app


def test_health_reports_the_engine_version():
    client = TestClient(create_app())

    response = client.get("/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": sahachar.__version__}


def test_every_route_is_versioned_and_in_the_openapi_document():
    client = TestClient(create_app())

    paths = client.get("/v1/openapi.json").json()["paths"]

    assert "/v1/health" in paths
    assert all(path.startswith("/v1/") for path in paths)
