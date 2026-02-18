from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field
from typing import Optional, List
from uuid import UUID, uuid4
from datetime import datetime

# ---------------------------------------------------------------------------
# App initialisation
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Schedule Management API",
    description="A simple CRUD backend service for managing schedule items.",
    version="1.0.0",
)

# ---------------------------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------------------------

class ScheduleItemBase(BaseModel):
    """Fields that the client supplies on create / update."""
    title: str = Field(..., min_length=1, max_length=200, examples=["Team Standup"])
    description: Optional[str] = Field(None, max_length=1000, examples=["Daily sync meeting"])
    start_time: datetime = Field(..., examples=["2025-06-01T09:00:00"])
    end_time: datetime = Field(..., examples=["2025-06-01T09:30:00"])


class ScheduleItemCreate(ScheduleItemBase):
    """Request body for creating a new schedule item."""
    pass


class ScheduleItemUpdate(BaseModel):
    """Request body for updating an existing schedule item.
    All fields are optional so the client can do partial updates (PATCH-style).
    """
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None


class ScheduleItem(ScheduleItemBase):
    """Full schedule item as stored and returned by the API."""
    id: UUID = Field(default_factory=uuid4)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# In-memory data store
# ---------------------------------------------------------------------------

db: List[ScheduleItem] = []

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def find_item(item_id: UUID) -> Optional[ScheduleItem]:
    """Return the item matching *item_id*, or None if not found."""
    return next((item for item in db if item.id == item_id), None)


def validate_times(start_time: Optional[datetime], end_time: Optional[datetime]) -> None:
    """Raise 422 if end_time is not strictly after start_time."""
    if start_time is not None and end_time is not None:
        if end_time <= start_time:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="end_time must be strictly after start_time.",
            )


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/", tags=["Health"])
def root():
    """Health-check / welcome endpoint."""
    return {"message": "Schedule Management API is running. Visit /docs for the interactive API docs."}


# --- CREATE -----------------------------------------------------------------

@app.post(
    "/schedules",
    response_model=ScheduleItem,
    status_code=status.HTTP_201_CREATED,
    tags=["Schedules"],
    summary="Create a new schedule item",
)
def create_schedule(payload: ScheduleItemCreate) -> ScheduleItem:
    """Create a new schedule item and persist it in the in-memory store."""
    validate_times(payload.start_time, payload.end_time)

    item = ScheduleItem(**payload.model_dump())
    db.append(item)
    return item


# --- READ ALL ---------------------------------------------------------------

@app.get(
    "/schedules",
    response_model=List[ScheduleItem],
    tags=["Schedules"],
    summary="List all schedule items",
)
def list_schedules() -> List[ScheduleItem]:
    """Return every schedule item, ordered by start_time (ascending)."""
    return sorted(db, key=lambda s: s.start_time)


# --- READ BY ID -------------------------------------------------------------

@app.get(
    "/schedules/{item_id}",
    response_model=ScheduleItem,
    tags=["Schedules"],
    summary="Retrieve a schedule item by ID",
)
def get_schedule(item_id: UUID) -> ScheduleItem:
    """Return a single schedule item identified by its UUID."""
    item = find_item(item_id)
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Schedule item with id '{item_id}' not found.",
        )
    return item


# --- UPDATE -----------------------------------------------------------------

@app.put(
    "/schedules/{item_id}",
    response_model=ScheduleItem,
    tags=["Schedules"],
    summary="Update a schedule item (partial update supported)",
)
def update_schedule(item_id: UUID, payload: ScheduleItemUpdate) -> ScheduleItem:
    """Update one or more fields of an existing schedule item.

    Only the fields provided in the request body are changed; the rest keep
    their current values.
    """
    item = find_item(item_id)
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Schedule item with id '{item_id}' not found.",
        )

    # Apply only the supplied (non-None) fields
    update_data = payload.model_dump(exclude_unset=True)
    updated_item = item.model_copy(update=update_data)

    # Validate resulting times after merge
    validate_times(updated_item.start_time, updated_item.end_time)

    # Replace the old record in the store
    idx = db.index(item)
    db[idx] = updated_item
    return updated_item


# --- DELETE -----------------------------------------------------------------

@app.delete(
    "/schedules/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Schedules"],
    summary="Delete a schedule item",
)
def delete_schedule(item_id: UUID) -> None:
    """Permanently remove a schedule item from the store."""
    item = find_item(item_id)
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Schedule item with id '{item_id}' not found.",
        )
    db.remove(item)
