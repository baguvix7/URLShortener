"""
utils.py
--------
Utility functions used across the application.
"""

import random
import string

from sqlalchemy.orm import Session

from app.config import settings


# Characters used in short code generation — alphanumeric, case-sensitive.
# Pool size: 62 characters → 62^6 ≈ 56 billion possible 6-character codes.
_ALPHABET = string.ascii_letters + string.digits


def generate_short_code(length: int | None = None) -> str:
    """Generate a random alphanumeric short code.

    Args:
        length: Number of characters. Defaults to settings.short_code_length.

    Returns:
        A random string of the requested length, e.g. "aB3xY9".
    """
    n = length or settings.short_code_length
    return "".join(random.choices(_ALPHABET, k=n))


def generate_unique_short_code(db: Session) -> str:
    """Generate a short code that does not already exist in the database.

    Retries up to 10 times before raising a RuntimeError. In practice,
    with a 62^6 ≈ 56B code space and a reasonable number of entries,
    collisions are astronomically rare.

    Args:
        db: Active SQLAlchemy session used to check for existing codes.

    Returns:
        A unique short code string.

    Raises:
        RuntimeError: If a unique code cannot be generated in 10 attempts.
    """
    from app.models import URL  # local import to avoid circular dependency

    for _ in range(10):
        code = generate_short_code()
        exists = db.query(URL).filter(URL.short_code == code).first()
        if not exists:
            return code

    raise RuntimeError(
        "Could not generate a unique short code after 10 attempts. "
        "Consider increasing SHORT_CODE_LENGTH in .env."
    )
