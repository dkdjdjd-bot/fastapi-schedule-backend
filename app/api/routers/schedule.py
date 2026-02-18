"""API router for Schedule Item CRUD endpoints."""

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlmodel import Session

from app import crud
from app.dependencies import get_session
from app.schemas.schedule import ScheduleItemCreate, ScheduleItemRead, ScheduleItemUpdate

router = APIRouter(
    prefix="/schedules",
    tags=["Schedules"],
)


# ---------------------------------------------------------------------------
# CREATE
# ---------------------------------------------------------------------------

@router.post(
    "",
    response_model=ScheduleItemRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new schedule item",
)
def create_schedule(
    payload: ScheduleItemCreate,
    session: Session = Depends(get_session),
) -> ScheduleItemRead:
    """Create a new schedule item.

    - **title**: required, 1–200 characters.
    - **description**: optional, up to 1 000 characters.
    - **start_time**: ISO 8601 datetime.
    - **end_time**: ISO 8601 datetime; must be strictly after ``start_time``.

    Returns the newly created item including its server-generated ``id`` and
    ``created_at`` fields.
    """
    return crud.schedule.create_schedule_item(session, payload)


# ---------------------------------------------------------------------------
# READ ALL
# ---------------------------------------------------------------------------

@router.get(
    "",
    response_model=List[ScheduleItemRead],
    summary="List all schedule items",
)
def list_schedules(
    session: Session = Depends(get_session),
) -> List[ScheduleItemRead]:
    """Return every schedule item ordered by ``start_time`` ascending."""
    return crud.schedule.get_schedule_items(session)


# ---------------------------------------------------------------------------
# READ ONE
# ---------------------------------------------------------------------------

@router.get(
    "/{item_id}",
    response_model=ScheduleItemRead,
    summary="Retrieve a schedule item by ID",
    responses={404: {"description": "Item not found"}},
)
def get_schedule(
    item_id: UUID,
    session: Session = Depends(get_session),
) -> ScheduleItemRead:
    """Return a single schedule item identified by its UUID primary key."""
    from fastapi import HTTPException

    item = crud.schedule.get_schedule_item_by_id(session, item_id)
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Schedule item with id '{item_id}' not found.",
        )
    return item


# ---------------------------------------------------------------------------
# UPDATE
# ---------------------------------------------------------------------------

@router.put(
    "/{item_id}",
    response_model=ScheduleItemRead,
    summary="Update a schedule item (partial update supported)",
    responses={404: {"description": "Item not found"}},
)
def update_schedule(
    item_id: UUID,
    payload: ScheduleItemUpdate,
    session: Session = Depends(get_session),
) -> ScheduleItemRead:
    """Partially update an existing schedule item.

    Only the fields present in the request body are modified; omitted fields
    keep their current database values.
    """
    return crud.schedule.update_schedule_item(session, item_id, payload)


# ---------------------------------------------------------------------------
# DELETE
# ---------------------------------------------------------------------------

@router.delete(
    "/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a schedule item",
    responses={404: {"description": "Item not found"}},
)
def delete_schedule(
    item_id: UUID,
    session: Session = Depends(get_session),
) -> None:
    """Permanently remove a schedule item from the database."""
    crud.schedule.delete_schedule_item(session, item_id)
