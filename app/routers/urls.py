"""
routers/urls.py
---------------
All five URL shortener endpoints.

Route summary:
    POST   /shorten               → create a new short URL          (201)
    GET    /shorten/{short_code}  → retrieve original URL            (200)
    PUT    /shorten/{short_code}  → update the target URL            (200)
    DELETE /shorten/{short_code}  → delete a short URL               (204)
    GET    /shorten/{short_code}/stats → access statistics           (200)

Every route that looks up a short code calls _get_url_or_404(), which
returns 404 if the code does not exist in the database, keeping the
not-found logic in one place.
"""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import URL
from app.schemas import URLCreate, URLUpdate, URLResponse, URLStatsResponse
from app.utils import generate_unique_short_code

router = APIRouter(prefix="/shorten", tags=["URLs"])


# ---------------------------------------------------------------------------
# Private helper
# ---------------------------------------------------------------------------

def _get_url_or_404(short_code: str, db: Session) -> URL:
    """Fetch a URL record by short_code or raise HTTP 404.

    Args:
        short_code: The 6-character code from the URL path.
        db:         Active database session.

    Returns:
        The matching URL ORM object.

    Raises:
        HTTPException(404): If no record with this short_code exists.
    """
    record = db.query(URL).filter(URL.short_code == short_code).first()
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Short code '{short_code}' not found.",
        )
    return record


# ---------------------------------------------------------------------------
# POST /shorten — Create a new short URL
# ---------------------------------------------------------------------------

@router.post(
    "/",
    response_model=URLResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new short URL",
    responses={
        400: {"description": "Invalid or missing URL in request body"},
    },
)
def create_short_url(payload: URLCreate, db: Session = Depends(get_db)):
    """Accept a long URL and return a newly created short URL record.

    - Validates that `url` is a well-formed HTTP/HTTPS URL (Pydantic HttpUrl).
    - Generates a unique 6-character alphanumeric short code.
    - Persists the record and returns it with HTTP 201.
    """
    short_code = generate_unique_short_code(db)

    record = URL(
        url=str(payload.url),
        short_code=short_code,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return record


# ---------------------------------------------------------------------------
# GET /shorten/{short_code} — Retrieve original URL
# ---------------------------------------------------------------------------

@router.get(
    "/{short_code}",
    response_model=URLResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve the original URL for a short code",
    responses={
        404: {"description": "Short code not found"},
    },
)
def get_original_url(short_code: str, db: Session = Depends(get_db)):
    """Return the full URL record for the given short code.

    Also increments `access_count` by 1 on every successful lookup,
    so that the /stats endpoint reflects actual usage.
    """
    record = _get_url_or_404(short_code, db)

    # Increment access counter
    record.access_count += 1
    db.commit()
    db.refresh(record)

    return record


# ---------------------------------------------------------------------------
# PUT /shorten/{short_code} — Update the target URL
# ---------------------------------------------------------------------------

@router.put(
    "/{short_code}",
    response_model=URLResponse,
    status_code=status.HTTP_200_OK,
    summary="Update the target URL for an existing short code",
    responses={
        400: {"description": "Invalid or missing URL in request body"},
        404: {"description": "Short code not found"},
    },
)
def update_short_url(
    short_code: str,
    payload: URLUpdate,
    db: Session = Depends(get_db),
):
    """Replace the long URL stored for a given short code.

    - The short code itself is never changed; only the target URL is updated.
    - `updated_at` is refreshed automatically by the SQLAlchemy `onupdate` hook.
    """
    record = _get_url_or_404(short_code, db)

    record.url = str(payload.url)
    record.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(record)

    return record


# ---------------------------------------------------------------------------
# DELETE /shorten/{short_code} — Delete a short URL
# ---------------------------------------------------------------------------

@router.delete(
    "/{short_code}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an existing short URL",
    responses={
        404: {"description": "Short code not found"},
    },
)
def delete_short_url(short_code: str, db: Session = Depends(get_db)):
    """Permanently remove a short URL record from the database.

    Returns HTTP 204 No Content on success (no response body).
    Returns HTTP 404 if the short code does not exist.
    """
    record = _get_url_or_404(short_code, db)

    db.delete(record)
    db.commit()

    # FastAPI automatically returns 204 with no body when the handler
    # returns None and status_code=204 is set.
    return None


# ---------------------------------------------------------------------------
# GET /shorten/{short_code}/stats — Access statistics
# ---------------------------------------------------------------------------

@router.get(
    "/{short_code}/stats",
    response_model=URLStatsResponse,
    status_code=status.HTTP_200_OK,
    summary="Get access statistics for a short URL",
    responses={
        404: {"description": "Short code not found"},
    },
)
def get_url_stats(short_code: str, db: Session = Depends(get_db)):
    """Return the full URL record including the cumulative access count.

    Does NOT increment access_count — statistics lookups are not counted
    as accesses to the shortened URL itself.
    """
    record = _get_url_or_404(short_code, db)
    return record
