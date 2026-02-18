"""Integration tests for the Schedule Management API.

TDD approach
------------
* Tests are written *before* the router implementation.
* Each test class is fully isolated: an in-memory SQLite database is created
  fresh for every test function via the ``client`` fixture.
* ``httpx`` + FastAPI's ``TestClient`` drive all HTTP assertions.
* The ``get_session`` dependency is overridden so every request hits the
  test-only database, never the development ``app.db``.

Run with::

    pytest app/tests/ -v
"""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from app.dependencies import get_session
from app.main import app as fastapi_app

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(name="client")
def client_fixture():
    """Yield a TestClient backed by an isolated in-memory SQLite database.

    Lifecycle per test function:
      1. Create a brand-new in-memory engine.
      2. Override ``get_session`` to use that engine.
      3. Create all tables.
      4. Yield the TestClient (tests run here).
      5. Drop all tables and clear the dependency override.
    """
    # In-memory SQLite – fast and fully isolated.
    test_engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,   # single shared connection → compatible with :memory:
    )

    # Import the model so SQLModel.metadata is populated.
    import app.models.schedule  # noqa: F401
    SQLModel.metadata.create_all(test_engine)

    def override_get_session():
        with Session(test_engine) as session:
            yield session

    fastapi_app.dependency_overrides[get_session] = override_get_session

    with TestClient(fastapi_app) as test_client:
        yield test_client

    SQLModel.metadata.drop_all(test_engine)
    fastapi_app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_BASE_TIME = datetime(2025, 6, 1, 9, 0, 0)

def _schedule_payload(**overrides) -> dict:
    """Return a valid ScheduleItemCreate payload, with optional overrides."""
    base = {
        "title": "Team Standup",
        "description": "Daily sync meeting",
        "start_time": _BASE_TIME.isoformat(),
        "end_time": (_BASE_TIME + timedelta(minutes=30)).isoformat(),
    }
    base.update(overrides)
    return base


def _create_item(client: TestClient, **overrides) -> dict:
    """POST a schedule item and assert 201; return the response JSON."""
    resp = client.post("/api/v1/schedules", json=_schedule_payload(**overrides))
    assert resp.status_code == 201, resp.text
    return resp.json()


# ===========================================================================
# Health-check
# ===========================================================================

class TestHealthCheck:
    def test_root_returns_200(self, client: TestClient):
        resp = client.get("/")
        assert resp.status_code == 200
        assert "message" in resp.json()


# ===========================================================================
# CREATE  –  POST /api/v1/schedules
# ===========================================================================

class TestCreateScheduleItem:
    def test_create_returns_201_with_full_body(self, client: TestClient):
        payload = _schedule_payload()
        resp = client.post("/api/v1/schedules", json=payload)

        assert resp.status_code == 201
        data = resp.json()
        assert data["title"] == payload["title"]
        assert data["description"] == payload["description"]
        assert "id" in data
        assert "created_at" in data

    def test_create_without_description(self, client: TestClient):
        payload = _schedule_payload()
        del payload["description"]
        resp = client.post("/api/v1/schedules", json=payload)
        assert resp.status_code == 201
        assert resp.json()["description"] is None

    def test_create_rejects_missing_title(self, client: TestClient):
        payload = _schedule_payload()
        del payload["title"]
        resp = client.post("/api/v1/schedules", json=payload)
        assert resp.status_code == 422

    def test_create_rejects_empty_title(self, client: TestClient):
        resp = client.post("/api/v1/schedules", json=_schedule_payload(title=""))
        assert resp.status_code == 422

    def test_create_rejects_end_before_start(self, client: TestClient):
        resp = client.post(
            "/api/v1/schedules",
            json=_schedule_payload(
                start_time=(_BASE_TIME + timedelta(hours=1)).isoformat(),
                end_time=_BASE_TIME.isoformat(),
            ),
        )
        assert resp.status_code == 422

    def test_create_rejects_end_equal_to_start(self, client: TestClient):
        t = _BASE_TIME.isoformat()
        resp = client.post("/api/v1/schedules", json=_schedule_payload(start_time=t, end_time=t))
        assert resp.status_code == 422

    def test_create_rejects_missing_start_time(self, client: TestClient):
        payload = _schedule_payload()
        del payload["start_time"]
        resp = client.post("/api/v1/schedules", json=payload)
        assert resp.status_code == 422

    def test_create_rejects_missing_end_time(self, client: TestClient):
        payload = _schedule_payload()
        del payload["end_time"]
        resp = client.post("/api/v1/schedules", json=payload)
        assert resp.status_code == 422


# ===========================================================================
# READ ALL  –  GET /api/v1/schedules
# ===========================================================================

class TestListScheduleItems:
    def test_empty_list_returns_200(self, client: TestClient):
        resp = client.get("/api/v1/schedules")
        assert resp.status_code == 200
        assert resp.json() == []

    def test_returns_all_created_items(self, client: TestClient):
        _create_item(client, title="A", start_time="2025-06-01T08:00:00", end_time="2025-06-01T08:30:00")
        _create_item(client, title="B", start_time="2025-06-01T10:00:00", end_time="2025-06-01T10:30:00")
        resp = client.get("/api/v1/schedules")
        assert resp.status_code == 200
        assert len(resp.json()) == 2

    def test_items_ordered_by_start_time_ascending(self, client: TestClient):
        _create_item(client, title="Later",  start_time="2025-06-01T10:00:00", end_time="2025-06-01T11:00:00")
        _create_item(client, title="Earlier", start_time="2025-06-01T08:00:00", end_time="2025-06-01T09:00:00")
        data = client.get("/api/v1/schedules").json()
        assert data[0]["title"] == "Earlier"
        assert data[1]["title"] == "Later"


# ===========================================================================
# READ ONE  –  GET /api/v1/schedules/{item_id}
# ===========================================================================

class TestGetScheduleItem:
    def test_get_existing_item(self, client: TestClient):
        created = _create_item(client)
        resp = client.get(f"/api/v1/schedules/{created['id']}")
        assert resp.status_code == 200
        assert resp.json()["id"] == created["id"]
        assert resp.json()["title"] == created["title"]

    def test_get_nonexistent_item_returns_404(self, client: TestClient):
        resp = client.get(f"/api/v1/schedules/{uuid4()}")
        assert resp.status_code == 404

    def test_get_invalid_uuid_returns_422(self, client: TestClient):
        resp = client.get("/api/v1/schedules/not-a-uuid")
        assert resp.status_code == 422


# ===========================================================================
# UPDATE  –  PUT /api/v1/schedules/{item_id}
# ===========================================================================

class TestUpdateScheduleItem:
    def test_update_title_only(self, client: TestClient):
        created = _create_item(client)
        resp = client.put(
            f"/api/v1/schedules/{created['id']}",
            json={"title": "Updated Title"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["title"] == "Updated Title"
        # Other fields must remain unchanged.
        assert data["start_time"] == created["start_time"]
        assert data["end_time"] == created["end_time"]
        assert data["description"] == created["description"]

    def test_update_description_to_none(self, client: TestClient):
        created = _create_item(client)
        resp = client.put(
            f"/api/v1/schedules/{created['id']}",
            json={"description": None},
        )
        assert resp.status_code == 200
        assert resp.json()["description"] is None

    def test_update_times(self, client: TestClient):
        created = _create_item(client)
        new_start = "2025-07-01T10:00:00"
        new_end   = "2025-07-01T11:00:00"
        resp = client.put(
            f"/api/v1/schedules/{created['id']}",
            json={"start_time": new_start, "end_time": new_end},
        )
        assert resp.status_code == 200
        assert resp.json()["start_time"] == new_start
        assert resp.json()["end_time"] == new_end

    def test_update_rejects_end_before_start(self, client: TestClient):
        created = _create_item(client)
        resp = client.put(
            f"/api/v1/schedules/{created['id']}",
            json={
                "start_time": "2025-06-01T10:00:00",
                "end_time":   "2025-06-01T09:00:00",
            },
        )
        assert resp.status_code == 422

    def test_update_nonexistent_returns_404(self, client: TestClient):
        resp = client.put(
            f"/api/v1/schedules/{uuid4()}",
            json={"title": "Ghost"},
        )
        assert resp.status_code == 404

    def test_update_empty_title_rejected(self, client: TestClient):
        created = _create_item(client)
        resp = client.put(
            f"/api/v1/schedules/{created['id']}",
            json={"title": ""},
        )
        assert resp.status_code == 422

    def test_update_preserves_id_and_created_at(self, client: TestClient):
        created = _create_item(client)
        resp = client.put(
            f"/api/v1/schedules/{created['id']}",
            json={"title": "New Name"},
        )
        assert resp.status_code == 200
        assert resp.json()["id"] == created["id"]
        assert resp.json()["created_at"] == created["created_at"]


# ===========================================================================
# DELETE  –  DELETE /api/v1/schedules/{item_id}
# ===========================================================================

class TestDeleteScheduleItem:
    def test_delete_existing_item_returns_204(self, client: TestClient):
        created = _create_item(client)
        resp = client.delete(f"/api/v1/schedules/{created['id']}")
        assert resp.status_code == 204

    def test_deleted_item_no_longer_retrievable(self, client: TestClient):
        created = _create_item(client)
        client.delete(f"/api/v1/schedules/{created['id']}")
        resp = client.get(f"/api/v1/schedules/{created['id']}")
        assert resp.status_code == 404

    def test_deleted_item_absent_from_list(self, client: TestClient):
        created = _create_item(client)
        client.delete(f"/api/v1/schedules/{created['id']}")
        items = client.get("/api/v1/schedules").json()
        assert all(item["id"] != created["id"] for item in items)

    def test_delete_nonexistent_returns_404(self, client: TestClient):
        resp = client.delete(f"/api/v1/schedules/{uuid4()}")
        assert resp.status_code == 404

    def test_double_delete_returns_404(self, client: TestClient):
        created = _create_item(client)
        client.delete(f"/api/v1/schedules/{created['id']}")
        resp = client.delete(f"/api/v1/schedules/{created['id']}")
        assert resp.status_code == 404
