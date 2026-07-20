"""
test_urls.py
------------
Test suite for all five URL shortener endpoints.

Coverage:
  - POST   /shorten        (create)
  - GET    /shorten/{code} (retrieve + access count increment)
  - PUT    /shorten/{code} (update)
  - DELETE /shorten/{code} (delete)
  - GET    /shorten/{code}/stats (statistics)

Each group tests both the happy path (2xx) and the relevant error cases
(400 for bad input, 404 for missing codes).
"""

import pytest

VALID_URL = "https://www.example.com/some/very/long/path?query=true"
UPDATED_URL = "https://www.example.com/updated/path"
INVALID_URL = "not-a-valid-url"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def create_url(client, url: str = VALID_URL) -> dict:
    """POST /shorten and return the parsed JSON response."""
    response = client.post("/shorten/", json={"url": url})
    return response


# ---------------------------------------------------------------------------
# POST /shorten — Create
# ---------------------------------------------------------------------------

class TestCreateShortURL:

    def test_create_returns_201(self, client):
        res = create_url(client)
        assert res.status_code == 201

    def test_create_response_shape(self, client):
        data = create_url(client).json()
        assert "id" in data
        assert "url" in data
        assert "shortCode" in data or "short_code" in data
        assert "createdAt" in data or "created_at" in data
        assert "updatedAt" in data or "updated_at" in data

    def test_create_stores_correct_url(self, client):
        data = create_url(client).json()
        assert data["url"] == VALID_URL

    def test_create_short_code_is_nonempty(self, client):
        data = create_url(client).json()
        code_key = "shortCode" if "shortCode" in data else "short_code"
        assert len(data[code_key]) > 0

    def test_create_two_codes_are_unique(self, client):
        code1 = create_url(client).json().get("short_code")
        code2 = create_url(client).json().get("short_code")
        assert code1 != code2

    def test_create_invalid_url_returns_400(self, client):
        res = client.post("/shorten/", json={"url": INVALID_URL})
        assert res.status_code == 422  # FastAPI returns 422 for Pydantic validation errors

    def test_create_missing_url_field_returns_422(self, client):
        res = client.post("/shorten/", json={})
        assert res.status_code == 422

    def test_create_empty_body_returns_422(self, client):
        res = client.post("/shorten/")
        assert res.status_code == 422


# ---------------------------------------------------------------------------
# GET /shorten/{short_code} — Retrieve
# ---------------------------------------------------------------------------

class TestRetrieveURL:

    def test_retrieve_returns_200(self, client):
        code = create_url(client).json()["short_code"]
        res = client.get(f"/shorten/{code}")
        assert res.status_code == 200

    def test_retrieve_returns_correct_url(self, client):
        code = create_url(client).json()["short_code"]
        data = client.get(f"/shorten/{code}").json()
        assert data["url"] == VALID_URL

    def test_retrieve_increments_access_count(self, client):
        code = create_url(client).json()["short_code"]
        client.get(f"/shorten/{code}")
        client.get(f"/shorten/{code}")
        client.get(f"/shorten/{code}")
        stats = client.get(f"/shorten/{code}/stats").json()
        # 3 GETs + 1 from the stats call itself is NOT counted, so expect 3
        assert stats["access_count"] == 3

    def test_retrieve_nonexistent_returns_404(self, client):
        res = client.get("/shorten/doesnotexist")
        assert res.status_code == 404


# ---------------------------------------------------------------------------
# PUT /shorten/{short_code} — Update
# ---------------------------------------------------------------------------

class TestUpdateURL:

    def test_update_returns_200(self, client):
        code = create_url(client).json()["short_code"]
        res = client.put(f"/shorten/{code}", json={"url": UPDATED_URL})
        assert res.status_code == 200

    def test_update_stores_new_url(self, client):
        code = create_url(client).json()["short_code"]
        client.put(f"/shorten/{code}", json={"url": UPDATED_URL})
        data = client.get(f"/shorten/{code}").json()
        assert data["url"] == UPDATED_URL

    def test_update_short_code_unchanged(self, client):
        code = create_url(client).json()["short_code"]
        data = client.put(f"/shorten/{code}", json={"url": UPDATED_URL}).json()
        assert data["short_code"] == code

    def test_update_nonexistent_returns_404(self, client):
        res = client.put("/shorten/doesnotexist", json={"url": UPDATED_URL})
        assert res.status_code == 404

    def test_update_invalid_url_returns_422(self, client):
        code = create_url(client).json()["short_code"]
        res = client.put(f"/shorten/{code}", json={"url": INVALID_URL})
        assert res.status_code == 422


# ---------------------------------------------------------------------------
# DELETE /shorten/{short_code} — Delete
# ---------------------------------------------------------------------------

class TestDeleteURL:

    def test_delete_returns_204(self, client):
        code = create_url(client).json()["short_code"]
        res = client.delete(f"/shorten/{code}")
        assert res.status_code == 204

    def test_delete_removes_record(self, client):
        code = create_url(client).json()["short_code"]
        client.delete(f"/shorten/{code}")
        res = client.get(f"/shorten/{code}")
        assert res.status_code == 404

    def test_delete_nonexistent_returns_404(self, client):
        res = client.delete("/shorten/doesnotexist")
        assert res.status_code == 404

    def test_delete_twice_second_is_404(self, client):
        code = create_url(client).json()["short_code"]
        client.delete(f"/shorten/{code}")
        res = client.delete(f"/shorten/{code}")
        assert res.status_code == 404


# ---------------------------------------------------------------------------
# GET /shorten/{short_code}/stats — Statistics
# ---------------------------------------------------------------------------

class TestURLStats:

    def test_stats_returns_200(self, client):
        code = create_url(client).json()["short_code"]
        res = client.get(f"/shorten/{code}/stats")
        assert res.status_code == 200

    def test_stats_initial_access_count_is_zero(self, client):
        code = create_url(client).json()["short_code"]
        data = client.get(f"/shorten/{code}/stats").json()
        assert data["access_count"] == 0

    def test_stats_access_count_reflects_gets(self, client):
        code = create_url(client).json()["short_code"]
        for _ in range(5):
            client.get(f"/shorten/{code}")
        data = client.get(f"/shorten/{code}/stats").json()
        assert data["access_count"] == 5

    def test_stats_contains_all_fields(self, client):
        code = create_url(client).json()["short_code"]
        data = client.get(f"/shorten/{code}/stats").json()
        for field in ("id", "url", "short_code", "created_at", "updated_at", "access_count"):
            assert field in data, f"Missing field: {field}"

    def test_stats_nonexistent_returns_404(self, client):
        res = client.get("/shorten/doesnotexist/stats")
        assert res.status_code == 404


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

class TestHealthCheck:

    def test_health_returns_200(self, client):
        res = client.get("/health")
        assert res.status_code == 200
        assert res.json() == {"status": "ok"}
