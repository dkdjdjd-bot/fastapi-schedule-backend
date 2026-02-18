# Schedule Management Backend

A simple FastAPI-based backend service for managing schedule items, featuring full CRUD operations and an in-memory data store.

---

## Project Structure

```
fastapi-schedule-backend/
├── main.py           # FastAPI application (models + endpoints)
├── requirements.txt  # Python dependencies
└── README.md         # This file
```

---

## Prerequisites

- Python **3.10+**
- `pip` (or any compatible package manager)

---

## Setup & Run

### 1. Create and activate a virtual environment *(recommended)*

```bash
python -m venv .venv

# macOS / Linux
source .venv/bin/activate

# Windows (PowerShell)
.venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Start the server with Uvicorn

```bash
uvicorn main:app --reload
```

| Flag       | Purpose                                      |
|------------|----------------------------------------------|
| `main:app` | Points to the `app` object inside `main.py`  |
| `--reload` | Auto-restarts on code changes (dev mode)     |

The server will start at **`http://127.0.0.1:8000`** by default.

#### Optional flags

```bash
# Custom host and port
uvicorn main:app --reload --host 0.0.0.0 --port 8080
```

---

## Interactive API Documentation

Once the server is running, open your browser and visit:

| UI         | URL                                    |
|------------|----------------------------------------|
| Swagger UI | <http://127.0.0.1:8000/docs>           |
| ReDoc      | <http://127.0.0.1:8000/redoc>          |

---

## API Endpoints

| Method   | Path                    | Description                    |
|----------|-------------------------|--------------------------------|
| `GET`    | `/`                     | Health-check / welcome         |
| `POST`   | `/schedules`            | Create a new schedule item     |
| `GET`    | `/schedules`            | List all schedule items        |
| `GET`    | `/schedules/{item_id}`  | Get a single item by UUID      |
| `PUT`    | `/schedules/{item_id}`  | Update an item (partial OK)    |
| `DELETE` | `/schedules/{item_id}`  | Delete an item                 |

---

## Data Model

### `ScheduleItem`

| Field         | Type            | Notes                          |
|---------------|-----------------|--------------------------------|
| `id`          | `UUID`          | Auto-generated on creation     |
| `title`       | `str`           | Required, 1–200 characters     |
| `description` | `str` (opt.)    | Optional, up to 1 000 chars    |
| `start_time`  | `datetime`      | ISO 8601, e.g. `2025-06-01T09:00:00` |
| `end_time`    | `datetime`      | Must be **after** `start_time` |
| `created_at`  | `datetime`      | Auto-generated (UTC) on creation |

---

## Example Usage

### Create a schedule item

```bash
curl -X POST http://127.0.0.1:8000/schedules \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Team Standup",
    "description": "Daily sync meeting",
    "start_time": "2025-06-01T09:00:00",
    "end_time": "2025-06-01T09:30:00"
  }'
```

**Response `201 Created`:**
```json
{
  "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "title": "Team Standup",
  "description": "Daily sync meeting",
  "start_time": "2025-06-01T09:00:00",
  "end_time": "2025-06-01T09:30:00",
  "created_at": "2025-05-28T12:00:00.000000"
}
```

### List all items

```bash
curl http://127.0.0.1:8000/schedules
```

### Get item by ID

```bash
curl http://127.0.0.1:8000/schedules/<item_id>
```

### Update an item

```bash
curl -X PUT http://127.0.0.1:8000/schedules/<item_id> \
  -H "Content-Type: application/json" \
  -d '{"title": "Updated Standup", "end_time": "2025-06-01T09:45:00"}'
```

### Delete an item

```bash
curl -X DELETE http://127.0.0.1:8000/schedules/<item_id>
```

Returns `204 No Content` on success.

---

## Notes

- **In-memory storage** — data is lost when the server restarts. Swap `db: List[ScheduleItem]` with a real database (e.g. PostgreSQL via SQLAlchemy or SQLModel) for production use.
- **Validation** — `end_time` must be strictly after `start_time`; violating this returns `422 Unprocessable Entity`.
- **Partial updates** — the `PUT /schedules/{id}` endpoint accepts any subset of the updatable fields; omitted fields remain unchanged.
