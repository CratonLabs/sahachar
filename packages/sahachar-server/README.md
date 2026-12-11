# sahachar-server

Sahachar's HTTP API (ADR 0007): FastAPI on uvicorn, every route under `/v1`, its OpenAPI
document at `/v1/openapi.json`. The web widget, the human console and every channel
adapter use this API and nothing else.
