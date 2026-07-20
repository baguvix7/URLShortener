"""
models.py
---------
SQLAlchemy ORM model for the `urls` table.

Each row represents one shortened URL entry. The `access_count` column
is incremented atomically on every successful GET /shorten/{code} request,
making it the source of truth for the statistics endpoint.
"""

from datetime import datetime, timezone

from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func

from app.database import Base


class URL(Base):
    """Represents a single shortened URL record in the database.

    Attributes:
        id          -- Auto-incrementing primary key.
        url         -- The original long URL supplied by the client.
        short_code  -- The randomly generated 6-character identifier (unique).
        created_at  -- UTC timestamp set once on creation.
        updated_at  -- UTC timestamp updated on every PUT request.
        access_count-- Running count of GET /shorten/{code} hits.
    """

    __tablename__ = "urls"

    id           = Column(Integer, primary_key=True, index=True)
    url          = Column(String, nullable=False)
    short_code   = Column(String, unique=True, index=True, nullable=False)
    created_at   = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at   = Column(DateTime(timezone=True), server_default=func.now(),
                          onupdate=func.now(), nullable=False)
    access_count = Column(Integer, default=0, nullable=False)
