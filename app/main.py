"""FastAPI application factory and lifecycle handlers."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routers import schedule as schedule_router
from app.core.config import settings
from app.core.database import create_db_and_tables


# ---------------------------------------------------------------------------
# Lifespan  (replaces deprecated @app.on_event("startup"))
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler.

    - **startup**: create all database tables (idempotent).
    - **shutdown**: nothing special required for SQLite; add cleanup here for
      connection-pool flushing if migrating to PostgreSQL.
    """
    create_db_and_tables()
    yield
    # Shutdown logic can go here.


# ---------------------------------------------------------------------------
# Application instance
# ---------------------------------------------------------------------------

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=settings.APP_DESCRIPTION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)


# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------

app.include_router(
    schedule_router.router,
    prefix="/api/v1",
)


# ---------------------------------------------------------------------------
# Health-check
# ---------------------------------------------------------------------------

@app.get("/", tags=["Health"], summary="Health check")
def root() -> dict:
    """Return a simple liveness message."""
    return {
        "message": f"{settings.APP_NAME} is running.",
        "version": settings.APP_VERSION,
        "docs": "/docs",
    }
