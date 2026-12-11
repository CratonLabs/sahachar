# ADR 0007: The tech stack

Status: Accepted, 2026-12-11

## Context

Sahachar is deployed by banks, insurers and government departments, often on their own
machines and sometimes with no internet route for the model, and run by its authors as a
hosted service (ADR 0001). It began inside Claim-max, whose stack is proven and whose code
may move across. Every component must be compatible with Apache-2.0: no GPL or AGPL
component is linked or bundled.

## Decision

### Shape

- **A modular monolith.** One deployable server and one worker, one Postgres database
  with a schema per module, events between modules through an outbox. A module can be
  split out later because its boundary is enforced now. (Same reasoning as Claim-max:
  microservices cost more than they give a small team; serverless suits neither
  long-running model calls nor Postgres connection pools.)
- **API first, and an embeddable widget.** Everything a person or a staff member can do
  is in a versioned HTTP API (`/v1`), so a deployer can build its own front end (its
  mobile app, its IVR). The engine also ships an embeddable web widget and a human
  console built only on that API.
- **The engine stays free of frameworks.** `packages/sahachar` is plain Python with no
  web, database or model dependency. The server, the store and the adapters are separate
  packages that depend on it, never the reverse.

### Layers

| Layer | Choice | Licence | Why |
|---|---|---|---|
| Language | Python 3.12, type-checked with mypy (strict on the engine) | PSF, MIT | Document and language work; Claim-max's libraries |
| Packaging | uv workspace, `uv_build` | Apache-2.0 / MIT | One lock for every package |
| HTTP API | FastAPI on uvicorn; server-sent events for streamed replies | MIT, BSD-3 | OpenAPI from the code; typed models |
| Database | PostgreSQL 16 with **pgvector** | PostgreSQL | One store for the record, the corpus and the queue; vectors beside full-text search |
| Database access | SQLAlchemy Core, psycopg 3, Alembic | MIT, LGPL-3.0 (used unmodified, dynamically), MIT | As Claim-max |
| Jobs and events | Postgres queue (`FOR UPDATE SKIP LOCKED`) and an outbox | — | No new moving part until throughput needs one |
| Object storage | Any S3-compatible service, or a local folder on a single box | — | Deployers keep their own storage |
| Corpus retrieval | Postgres full-text search plus pgvector, with a small multilingual embedding model served by llama.cpp; citations checked by code (ADR 0003) | — | No search cluster to run |
| Language models | **Adapters behind one contract.** Embedded: llama.cpp server (MIT) with an open-weight model (default IBM Granite 4.0 1B, Apache-2.0, as measured in Claim-max). Hosted: OpenAI-compatible endpoints (vLLM, Ollama and most providers), and native adapters as deployers need them | MIT, Apache-2.0 | Runs with no internet; a deployer may plug in a larger model under its own privacy rules |
| Speech and translation | Adapters: Bhashini for Indian government deployments; an embedded speech model as the offline fallback | — | Chosen with the voice slice |
| Documents | pypdf, pypdfium2, Tesseract OCR | BSD-3, Apache-2.0 / BSD-3, Apache-2.0 | As Claim-max; PyMuPDF (AGPL) and Poppler (GPL) rejected |
| Web widget | A Web Component built with Lit, TypeScript; one script tag | BSD-3 | Drops into any site, whatever its framework |
| Human console | React with Vite, TypeScript | MIT | As Claim-max's workspaces |
| Channels | Adapters: web (widget), WhatsApp Business Platform, SMS, voice menus | — | Chosen per deployment; the case record is the same on every channel |
| Staff identity | OpenID Connect against the deployer's identity provider; Keycloak (Apache-2.0) as the reference | Apache-2.0 | Banks and departments already run single sign-on |
| Person identity | One-time codes over SMS or WhatsApp, or the deployer's own session (its app or portal) through a signed hand-off | — | The person may already be signed in to the deployer |
| Authorisation | An in-process relation table ("assisted by", "member of", "assigned to") modelled so OpenFGA can replace it | — | Relations are the model; decisions are explainable |
| Observability | OpenTelemetry traces, prometheus-client metrics, structured logs with no personal values | Apache-2.0 | Vendor-neutral |
| Delivery | OCI container images; Docker Compose for one box; a Helm chart for Kubernetes | — | What BFSI and government operations teams run |
| Supply chain | SBOM and signed images for every release; pip-audit in the gate | Apache-2.0 | Procurement asks for them |
| CI | GitHub Actions running `./mk check` and nothing else | — | One gate, local and remote |
| Documentation site | MkDocs with the Material theme | MIT | Docs from the repository |

### The hosted service

The hosted service follows Claim-max's cloud plan: compute on AWS in Mumbai (ap-south-1),
Postgres on Supabase, infrastructure in OpenTofu, kept portable to GCP. The engine never
depends on anything only the hosted service has: Supabase is used as plain Postgres and
plain S3-compatible storage.

## Chosen later, with their slices

- The embedding model for retrieval (candidates: multilingual-e5-small, bge-m3; both MIT).
- The offline speech model, and the voice-menu (IVR) provider.
- The WhatsApp business service provider for the hosted service.
- Native adapters for specific hosted model providers.

## Consequences

- A deployer needs Postgres 16 with pgvector, somewhere to keep files, and a machine that
  can run the embedded model (about 3 GB of memory). Nothing else.
- Each new dependency is added to `docs/build-vs-buy.md` with its licence before use.
