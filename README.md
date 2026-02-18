# Schedule Management API

A production-style FastAPI backend for managing schedule items, built with:

- **FastAPI** – high-performance async web framework
- **SQLModel** – unified ORM + Pydantic validation (built on SQLAlchemy & Pydantic v2)
- **SQLite** (default) / **PostgreSQL** (optional) – pluggable via a single env var
- **pytest + httpx** – full integration test suite following TDD principles

---

## Project Structure

```
fastapi-schedule-backend/
├── app/
│   ├── __init__.py
│   ├── main.py                     # FastAPI app, lifespan, router registration
│   ├── dependencies.py             # Shared FastAPI dependencies (DB session)
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py               # Pydantic Settings (env vars / .env file)
│   │   └── database.py             # Engine, session factory, table helpers
│   ├── models/
│   │   ├── __init__.py
│   │   └── schedule.py             # SQLModel ORM table model
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── schedule.py             # Pydantic schemas: Create / Update / Read
│   ├── crud/
│   │   ├── __init__.py
│   │   └── schedule.py             # CRUD functions (no HTTP concerns)
│   ├── api/
│   │   ├── __init__.py
│   │   └── routers/
│   │       ├── __init__.py
│   │       └── schedule.py         # APIRouter with all 5 endpoints
│   └── tests/
│       ├── __init__.py
│       └── test_schedule_api.py    # Integration test suite (TDD)
├── scripts/
│   └── init_db.py                  # Manual DB initialisation helper
├── .env.example                    # Environment variable reference
├── pyproject.toml                  # Project metadata and dependencies
├── requirements.txt                # Legacy pip requirements (kept for compatibility)
└── README.md
```

---

## Prerequisites

| Tool | Minimum version |
|------|----------------|
| Python | 3.10 |
| pip | 23+ |

---

## Installation

### 1 – Clone / enter the project directory

```bash
cd fastapi-schedule-backend
```

### 2 – Create and activate a virtual environment

```bash
python -m venv .venv

# macOS / Linux
source .venv/bin/activate

# Windows (PowerShell)
.venv\Scripts\Activate.ps1
```

### 3 – Install dependencies

```bash
# Production + dev dependencies (recommended)
pip install -e ".[dev]"

# Production only
pip install -e .
```

### 4 – Configure environment variables

```bash
cp .env.example .env
# Edit .env if you want to change DATABASE_URL or any other setting.
```

---

## Running the Application

```bash
uvicorn app.main:app --reload
```

| Flag | Purpose |
|------|---------|
| `app.main:app` | Module path to the FastAPI instance |
| `--reload` | Auto-restart on code changes (dev mode only) |

The server starts at **`http://127.0.0.1:8000`**.

### Custom host / port

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8080
```

### Interactive API documentation

| UI | URL |
|----|-----|
| Swagger UI | <http://127.0.0.1:8000/docs> |
| ReDoc | <http://127.0.0.1:8000/redoc> |

---

## Environment Variables

All variables can be set in a `.env` file at the project root (copied from `.env.example`) or exported as real environment variables. Real environment variables always take precedence.

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `sqlite:///./app.db` | SQLAlchemy database URL |
| `DATABASE_ECHO` | `false` | Print SQL statements to stdout |
| `APP_NAME` | `Schedule Management API` | API title shown in docs |
| `APP_VERSION` | `2.0.0` | API version shown in docs |

### Switching to PostgreSQL

```bash
# .env
DATABASE_URL=postgresql://user:password@localhost:5432/schedule_db
```

`psycopg2-binary` is already listed as a dependency so no extra install is needed.

---

## Database Initialisation

The application automatically creates tables on startup via the lifespan handler. For manual initialisation (e.g. in CI pipelines or Docker entrypoints):

```bash
python scripts/init_db.py
```

---

## Running Tests

Tests use an isolated **in-memory SQLite** database — no `.env` setup required.

```bash
# Run the full suite
pytest

# Verbose output with short tracebacks (default via pyproject.toml)
pytest -v --tb=short

# Run a specific test class
pytest app/tests/test_schedule_api.py::TestCreateScheduleItem -v

# Run a single test
pytest app/tests/test_schedule_api.py::TestDeleteScheduleItem::test_double_delete_returns_404 -v
```

---

## API Reference

### Base URL

```
http://127.0.0.1:8000/api/v1
```

### Endpoints

| Method | Path | Status codes | Description |
|--------|------|-------------|-------------|
| `GET` | `/` | 200 | Health check |
| `POST` | `/schedules` | 201, 422 | Create a schedule item |
| `GET` | `/schedules` | 200 | List all items (sorted by start_time ↑) |
| `GET` | `/schedules/{id}` | 200, 404, 422 | Get item by UUID |
| `PUT` | `/schedules/{id}` | 200, 404, 422 | Partial update |
| `DELETE` | `/schedules/{id}` | 204, 404 | Delete item |

### `ScheduleItem` schema

| Field | Type | Notes |
|-------|------|-------|
| `id` | `UUID` | Auto-generated (server-side) |
| `title` | `string` | Required · 1–200 chars |
| `description` | `string \| null` | Optional · max 1 000 chars |
| `start_time` | `datetime` | ISO 8601 |
| `end_time` | `datetime` | ISO 8601 · must be after `start_time` |
| `created_at` | `datetime` | Auto-generated (server-side, UTC) |

---

## Example `curl` Calls

### Create

```bash
curl -s -X POST http://localhost:8000/api/v1/schedules \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Team Standup",
    "description": "Daily 15-minute sync",
    "start_time": "2025-06-01T09:00:00",
    "end_time":   "2025-06-01T09:30:00"
  }' | python -m json.tool
```

### List all

```bash
curl -s http://localhost:8000/api/v1/schedules | python -m json.tool
```

### Get by ID

```bash
curl -s http://localhost:8000/api/v1/schedules/<uuid> | python -m json.tool
```

### Update (partial)

```bash
curl -s -X PUT http://localhost:8000/api/v1/schedules/<uuid> \
  -H "Content-Type: application/json" \
  -d '{"title": "Updated Standup", "end_time": "2025-06-01T09:45:00"}' \
  | python -m json.tool
```

### Delete

```bash
curl -s -o /dev/null -w "%{http_code}" \
  -X DELETE http://localhost:8000/api/v1/schedules/<uuid>
# → 204
```

---

## Design Decisions

| Decision | Rationale |
|----------|-----------|
| Three-schema pattern (`Create` / `Update` / `Read`) | Keeps request validation separate from the ORM model; avoids accidentally exposing or accepting server-set fields. |
| `ScheduleItemUpdate` all-optional fields | Enables true partial updates without a separate `PATCH` endpoint. |
| CRUD layer has no FastAPI imports | Pure Python functions; independently unit-testable without spinning up an HTTP server. |
| `lifespan` instead of `@app.on_event` | `on_event` is deprecated in FastAPI ≥ 0.93; `lifespan` is the modern replacement. |
| `StaticPool` in tests | Ensures pytest's in-memory SQLite uses a single connection so table state persists across the test request/response cycle. |
