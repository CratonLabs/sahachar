"""The HTTP application. Every route is under /v1; the OpenAPI document is at
/v1/openapi.json, so a deployer can build its own front end from it (ADR 0007)."""

from fastapi import APIRouter, FastAPI
from pydantic import BaseModel

import sahachar


class Health(BaseModel):
    status: str
    version: str


def create_app() -> FastAPI:
    app = FastAPI(
        title="Sahachar",
        version=sahachar.__version__,
        openapi_url="/v1/openapi.json",
        docs_url="/v1/docs",
        redoc_url=None,
    )
    v1 = APIRouter(prefix="/v1")

    @v1.get("/health", response_model=Health, tags=["operations"])
    def health() -> Health:
        return Health(status="ok", version=sahachar.__version__)

    app.include_router(v1)
    return app
