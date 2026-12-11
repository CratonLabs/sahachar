"""The sandbox's services are up and are what ADR 0007 says: Postgres 16 with pgvector,
and the embedded model behind llama.cpp's server.

These need `./mk up`. The model test is skipped where no model service is configured
(continuous integration does not build the model's image)."""

import os

import httpx
import psycopg
import pytest

DATABASE_URL = os.environ.get("SAHACHAR_DATABASE_URL", "")
LM_URL = os.environ.get("SAHACHAR_LM_URL", "")


def test_postgres_16_with_pgvector_is_available():
    assert DATABASE_URL, "SAHACHAR_DATABASE_URL is not set; start the sandbox with ./mk up"
    with psycopg.connect(DATABASE_URL, connect_timeout=5) as conn:
        major = conn.execute("SHOW server_version_num").fetchone()
        vector = conn.execute(
            "SELECT default_version FROM pg_available_extensions WHERE name = 'vector'"
        ).fetchone()

    assert major is not None and int(major[0]) // 10000 == 16
    assert vector is not None, "pgvector is not installed in the database image"


@pytest.mark.skipif(not LM_URL, reason="no embedded model service in this environment")
def test_the_embedded_model_is_serving():
    response = httpx.get(f"{LM_URL}/health", timeout=5)

    assert response.status_code == 200
