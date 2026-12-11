# Build or buy: every dependency, its licence and why

Every dependency is compatible with Apache-2.0: no GPL or AGPL component is linked or
bundled (ADR 0001). Add a row **before** a dependency is used. Exact versions are the ones
`uv.lock` (Python) or the image tag (services) resolves.

## In use

| Need | Chosen | Licence | Version | Instead of | Why |
|---|---|---|---|---|---|
| Dev container base | Ubuntu 24.04, uv | various permissive; uv Apache-2.0 / MIT | uv 0.13.7 | — | Everything runs in the container |
| Python packaging and lock | uv workspace, `uv_build` | Apache-2.0 / MIT | 0.13.x | pip-tools | One lock for every package |
| Lint and format | ruff | MIT | 0.16.8 | flake8, black, isort | One tool |
| Tests | pytest | MIT | 9.1.1 | — | — |
| Type checking | mypy | MIT | 1.20.2 | pyright (needs Node in the container) | Pure Python; strict on the engine |
| HTTP API | FastAPI, uvicorn (with Starlette, pydantic) | MIT, BSD-3 (MIT/BSD-3, MIT) | 0.167.0, 0.56.0 (1.10.0, 2.14.4) | Litestar, hand-written routing | OpenAPI from the code; Claim-max's choice |
| HTTP client (tests, adapters) | httpx | BSD-3 | 0.29.0 | requests | FastAPI's test client uses it; async |
| Postgres driver | psycopg 3 (binary) | LGPL-3.0, used unmodified and dynamically | 3.3.10 | asyncpg | Claim-max's choice; LGPL permits dynamic use from Apache-2.0 code |
| Database | PostgreSQL 16 with pgvector | PostgreSQL licence (both) | image `pgvector/pgvector:pg16` | a separate vector database | One store for record, corpus and queue |
| Embedded model runtime | llama.cpp server | MIT | release b12359 | Ollama, vLLM (GPU) | CPU-only, one binary, grammar-constrained JSON; as Claim-max |
| Embedded model | IBM Granite 4.0 1B, Q4_K_M GGUF | Apache-2.0 | revision `b27c2fe3`, SHA-256 checked | Qwen3, Phi-4-mini, SmolLM | Measured in Claim-max: fast enough on CPU, licence allows commercial use |
| SQL toolkit | SQLAlchemy Core | MIT | 2.1.10 | hand-written SQL strings | Typed tables, one engine; Claim-max's choice |
| Migrations | Alembic (with Mako, MIT) | MIT | 1.20.1 | a hand-kept version table | Explicit steps per revision; Claim-max's pattern of handing the connection in |
| CI | GitHub Actions (`actions/checkout`) | MIT | v4 | a self-hosted runner | Runs `./mk ci-up` and `./mk check`, nothing else |

## Decided, not yet in use (ADR 0007)

| Need | Chosen | Licence |
|---|---|---|
| Documents | pypdf, pypdfium2, Tesseract OCR | BSD-3, Apache-2.0 / BSD-3, Apache-2.0 |
| Web widget | Lit, TypeScript | BSD-3, Apache-2.0 |
| Human console | React, Vite, TypeScript | MIT, MIT, Apache-2.0 |
| Staff identity (reference) | Keycloak | Apache-2.0 |
| Observability | OpenTelemetry, prometheus-client | Apache-2.0, Apache-2.0 / BSD-2 |
| Advisories | pip-audit | Apache-2.0 |
| Documentation site | MkDocs, Material for MkDocs | BSD-2, MIT |

## Rejected

| Candidate | Licence | Why |
|---|---|---|
| PyMuPDF | AGPL-3.0 | Licence |
| Poppler | GPL-2.0 | Licence |
| MinIO as a bundled component | AGPL-3.0 | Licence; deployers may still point Sahachar at it as their own S3-compatible service |
