"""
main.py
-------
FastAPI application entry point.

Responsibilities:
  - Create the FastAPI app instance with metadata (title, version, docs URL).
  - Use a lifespan context manager to create DB tables on startup.
  - Register all routers.
  - Add a root health-check endpoint.

Run with:
    uvicorn app.main:app --reload
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import Base, engine
from app.routers import urls


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create all database tables on startup (if they don't already exist).

    Using SQLAlchemy's create_all() here means you never need to run a
    migration script manually for local development. In production, swap
    this out for Alembic migrations.
    """
    Base.metadata.create_all(bind=engine)
    yield
    # Shutdown logic (if any) goes here


app = FastAPI(
    title="URL Shortener API",
    description=(
        "A RESTful API to create, retrieve, update, and delete short URLs, "
        "with access-count statistics tracking."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------

app.include_router(urls.router)


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

@app.get("/health", tags=["Health"], summary="Service health check")
def health_check():
    """Returns 200 OK if the service is running."""
    return {"status": "ok"}
