"""
schemas.py
----------
Pydantic v2 request and response schemas.

Keeping these separate from the ORM models (models.py) is intentional:
  - ORM models map to database tables.
  - Schemas define what the API accepts and returns.
This separation means internal DB columns (e.g. access_count) are never
accidentally exposed unless explicitly included in a response schema.
"""

from datetime import datetime

from pydantic import BaseModel, HttpUrl, field_validator, ConfigDict


# ---------------------------------------------------------------------------
# Request schemas (what the client sends)
# ---------------------------------------------------------------------------

class URLCreate(BaseModel):
    """Body for POST /shorten — creates a new short URL."""

    url: HttpUrl

    @field_validator("url", mode="before")
    @classmethod
    def url_must_not_be_empty(cls, v: str) -> str:
        if not v or not str(v).strip():
            raise ValueError("url must not be empty")
        return v


class URLUpdate(BaseModel):
    """Body for PUT /shorten/{short_code} — updates the target URL."""

    url: HttpUrl

    @field_validator("url", mode="before")
    @classmethod
    def url_must_not_be_empty(cls, v: str) -> str:
        if not v or not str(v).strip():
            raise ValueError("url must not be empty")
        return v


# ---------------------------------------------------------------------------
# Response schemas (what the API returns)
# ---------------------------------------------------------------------------

class URLResponse(BaseModel):
    """Standard response for create, retrieve, and update endpoints."""

    id:         int
    url:        str
    short_code: str
    created_at: datetime
    updated_at: datetime

    # orm_mode (v1) renamed to from_attributes in Pydantic v2
    model_config = ConfigDict(from_attributes=True)


class URLStatsResponse(URLResponse):
    """Extended response for the GET /shorten/{short_code}/stats endpoint.

    Inherits all fields from URLResponse and adds access_count.
    """

    access_count: int


# ---------------------------------------------------------------------------
# Error schema (consistent error response shape across all 4xx responses)
# ---------------------------------------------------------------------------

class ErrorResponse(BaseModel):
    """Returned on 400 / 404 responses."""

    detail: str
