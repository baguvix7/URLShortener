# URL Shortener API

A production-structured RESTful API built with **FastAPI**, **SQLAlchemy**, and **SQLite** that shortens long URLs, tracks access statistics, and supports full CRUD operations.

---

## Features

- **Create** short URLs with randomly generated 6-character alphanumeric codes (62⁶ ≈ 56 billion possible codes)
- **Retrieve** the original URL from a short code
- **Update** the target URL of an existing short code
- **Delete** short URLs
- **Statistics** — track how many times each short URL has been accessed
- **Auto-generated docs** at `/docs` (Swagger UI) and `/redoc`
- **SQLite by default** — swap to PostgreSQL with a single `.env` change
- **Full test suite** with an isolated in-memory database

---

## Project Structure

```
url_shortener/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI app factory, lifespan, router registration
│   ├── config.py        # Pydantic settings loaded from .env
│   ├── database.py      # SQLAlchemy engine, session, Base
│   ├── models.py        # ORM model: URL table
│   ├── schemas.py       # Pydantic request/response schemas
│   ├── utils.py         # Short code generator with collision handling
│   └── routers/
│       └── urls.py      # All 5 endpoint handlers
├── tests/
│   ├── conftest.py      # pytest fixtures (in-memory DB + TestClient)
│   └── test_urls.py     # Full test suite (happy paths + error cases)
├── .env                 # Environment configuration
├── requirements.txt
└── README.md
```

---

## Getting Started

### 1. Clone and install

```bash
git clone <your-repo-url>
cd url_shortener

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt
```

### 2. Configure environment

The defaults in `.env` work out of the box with SQLite:

```env
DATABASE_URL=sqlite:///./shortener.db
SHORT_CODE_LENGTH=6
```

To use **PostgreSQL** instead, change one line:

```env
DATABASE_URL=postgresql://user:password@localhost:5432/shortener
```

No other code changes required.

### 3. Run the server

```bash
uvicorn app.main:app --reload
```

The API is now available at `http://localhost:8000`.
Interactive docs: `http://localhost:8000/docs`

---

## API Reference

### `POST /shorten` — Create a short URL

```bash
curl -X POST http://localhost:8000/shorten/ \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.example.com/some/long/url"}'
```

**201 Created**
```json
{
  "id": 1,
  "url": "https://www.example.com/some/long/url",
  "short_code": "aB3xY9",
  "created_at": "2024-09-01T12:00:00Z",
  "updated_at": "2024-09-01T12:00:00Z"
}
```

**422 Unprocessable Entity** — if `url` is missing or not a valid HTTP URL.

---

### `GET /shorten/{short_code}` — Retrieve original URL

```bash
curl http://localhost:8000/shorten/aB3xY9
```

**200 OK** — returns the URL record and increments `access_count`.
**404 Not Found** — if the short code does not exist.

---

### `PUT /shorten/{short_code}` — Update target URL

```bash
curl -X PUT http://localhost:8000/shorten/aB3xY9 \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.example.com/updated/url"}'
```

**200 OK** — returns updated record.
**404 Not Found** — if the short code does not exist.
**422 Unprocessable Entity** — if the new URL is invalid.

---

### `DELETE /shorten/{short_code}` — Delete a short URL

```bash
curl -X DELETE http://localhost:8000/shorten/aB3xY9
```

**204 No Content** — successfully deleted.
**404 Not Found** — if the short code does not exist.

---

### `GET /shorten/{short_code}/stats` — Access statistics

```bash
curl http://localhost:8000/shorten/aB3xY9/stats
```

**200 OK**
```json
{
  "id": 1,
  "url": "https://www.example.com/some/long/url",
  "short_code": "aB3xY9",
  "created_at": "2024-09-01T12:00:00Z",
  "updated_at": "2024-09-01T12:00:00Z",
  "access_count": 10
}
```

**404 Not Found** — if the short code does not exist.

> Note: Calling `/stats` does **not** increment the access count. Only `GET /shorten/{short_code}` does.

---

### `GET /health` — Health check

```bash
curl http://localhost:8000/health
# {"status": "ok"}
```

---

## Running Tests

```bash
pytest tests/ -v
```

The test suite uses an **in-memory SQLite database** — no setup needed, nothing written to disk. Each test gets a clean database state via transaction rollback.

Expected output:
```
tests/test_urls.py::TestCreateShortURL::test_create_returns_201            PASSED
tests/test_urls.py::TestCreateShortURL::test_create_response_shape         PASSED
tests/test_urls.py::TestCreateShortURL::test_create_stores_correct_url     PASSED
tests/test_urls.py::TestCreateShortURL::test_two_codes_are_unique          PASSED
...
tests/test_urls.py::TestURLStats::test_stats_access_count_reflects_gets    PASSED
tests/test_urls.py::TestHealthCheck::test_health_returns_200               PASSED

27 passed in 0.84s
```

---

## Design Decisions

**SQLite → PostgreSQL via one env var** — SQLAlchemy abstracts the database driver. `connect_args={"check_same_thread": False}` is only applied for SQLite connections; PostgreSQL connections skip it automatically.

**ORM models ≠ Pydantic schemas** — `models.py` maps to database columns; `schemas.py` defines what the API accepts and returns. This means internal fields (like `access_count`) are never accidentally exposed unless explicitly added to a response schema.

**`_get_url_or_404` helper** — All five endpoints that look up a short code share one function for the lookup + 404 logic, keeping it DRY.

**Stats don't count as accesses** — `GET /shorten/{code}/stats` reads `access_count` but does not increment it. Only `GET /shorten/{code}` (the "use this short URL" action) increments the counter, which matches the semantic intent.

**Collision-safe short code generation** — `generate_unique_short_code()` retries up to 10 times and raises a `RuntimeError` if it cannot find a unique code. With a 62⁶ ≈ 56B code space, this branch is unreachable under any realistic load.

---

## Deploying to Production

1. Replace SQLite with PostgreSQL in `.env`.
2. Replace `Base.metadata.create_all()` in `main.py` with [Alembic](https://alembic.sqlalchemy.org/) migrations.
3. Run behind a production ASGI server: `uvicorn app.main:app --workers 4`.
4. Add rate limiting (e.g. `slowapi`) to the create endpoint to prevent abuse.
