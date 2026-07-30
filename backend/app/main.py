from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.auth_routes import router as auth_router
from app.api.tenants import router as tenants_router
from app.catalog.catalog import upsert_seed_catalog
from app.core.config import get_settings
from app.core.db import SessionLocal, get_db


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    with SessionLocal() as db:
        upsert_seed_catalog(db)
    yield


app = FastAPI(title="Shadow-AI Discovery API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().dashboard_origins,
    allow_credentials=True,  # required for the httpOnly session cookie to flow
    allow_methods=["GET", "POST", "PUT"],
    allow_headers=["X-API-Key", "Content-Type"],
)
app.include_router(auth_router)
app.include_router(tenants_router)


@app.get("/health")
def health(db: Session = Depends(get_db)) -> dict:
    db.execute(text("SELECT 1"))
    return {"status": "ok", "db": "ok"}


@app.get("/config")
def config() -> dict:
    """Public, non-tenant deployment flags the dashboard needs to avoid
    offering features this deployment can't perform (e.g. the local-AI
    enrichment action when no model is configured — the report's 'dead
    action' finding). Exposes only booleans, no secrets."""
    settings = get_settings()
    return {"enrichment_enabled": settings.enrichment_enabled and settings.llm_model_path is not None}
