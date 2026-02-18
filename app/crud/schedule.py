"""CRUD operations for ScheduleItem.

All functions accept a SQLModel ``Session`` and return model instances (or
raise ``HTTPException`` for business-rule violations).  Keeping HTTP concerns
out of the CRUD layer keeps it independently testable.
"""

from typing import Optional, Sequence
from uuid import UUID

from fastapi import HTTPException, status
from sqlmodel import Session, select

from app.models.schedule import ScheduleItem
from app.schemas.schedule import ScheduleItemCreate, ScheduleItemUpdate


# ---------------------------------------------------------------------------
# Create
# ---------------------------------------------------------------------------

def create_schedule_item(session: Session, payload: ScheduleItemCreate) -> ScheduleItem:
    """Persist a new ScheduleItem and return the saved instance."""
    item = ScheduleItem.model_validate(payload)
    session.add(item)
    session.commit()
    session.refresh(item)
    return item


# ---------------------------------------------------------------------------
# Read
# ---------------------------------------------------------------------------

def get_schedule_items(session: Session) -> Sequence[ScheduleItem]:
    """Return all ScheduleItems ordered by start_time ascending."""
    statement = select(ScheduleItem).order_by(ScheduleItem.start_time)
    return session.exec(statement).all()


def get_schedule_item_by_id(session: Session, item_id: UUID) -> Optional[ScheduleItem]:
    """Return a single ScheduleItem by primary key, or None if absent."""
    return session.get(ScheduleItem, item_id)


# ---------------------------------------------------------------------------
# Update
# ---------------------------------------------------------------------------

def update_schedule_item(
    session: Session,
    item_id: UUID,
    payload: ScheduleItemUpdate,
) -> ScheduleItem:
    """Apply a partial update to an existing ScheduleItem.

    Raises:
        HTTPException 404 – if no item with *item_id* exists.
        HTTPException 422 – if the merged times are inconsistent.
    """
    item = get_schedule_item_by_id(session, item_id)
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Schedule item with id '{item_id}' not found.",
        )

    # Apply only the fields the client actually supplied.
    update_data = payload.model_dump(exclude_unset=True)
    item.sqlmodel_update(update_data)

    # Cross-field time validation after merge.
    _assert_end_after_start(item.start_time, item.end_time)

    session.add(item)
    session.commit()
    session.refresh(item)
    return item


# ---------------------------------------------------------------------------
# Delete
# ---------------------------------------------------------------------------

def delete_schedule_item(session: Session, item_id: UUID) -> None:
    """Delete a ScheduleItem by primary key.

    Raises:
        HTTPException 404 – if no item with *item_id* exists.
    """
    item = get_schedule_item_by_id(session, item_id)
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Schedule item with id '{item_id}' not found.",
        )
    session.delete(item)
    session.commit()


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------

def _assert_end_after_start(start_time, end_time) -> None:
    """Raise HTTP 422 if end_time is not strictly after start_time."""
    if start_time is not None and end_time is not None:
        if end_time <= start_time:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="end_time must be strictly after start_time.",
            )
