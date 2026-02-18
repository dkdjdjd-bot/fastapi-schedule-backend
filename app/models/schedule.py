"""SQLModel ORM model for a ScheduleItem row."""

from datetime import datetime, timezone
from typing import Optional
from uuid import UUID, uuid4

from sqlmodel import Field, SQLModel


def _utcnow() -> datetime:
    """Return the current UTC time as a timezone-aware datetime."""
    return datetime.now(tz=timezone.utc)


class ScheduleItem(SQLModel, table=True):
    """Persisted schedule item.

    The ``table=True`` flag tells SQLModel to register this class as a real
    database table (``scheduleitem`` by default, overridden to ``schedule_items``
    via ``__tablename__``).
    """

    __tablename__ = "schedule_items"  # type: ignore[assignment]

    # Primary key – UUID stored as a string in SQLite.
    id: Optional[UUID] = Field(
        default_factory=uuid4,
        primary_key=True,
        index=True,
        nullable=False,
    )

    title: str = Field(min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)

    start_time: datetime = Field()
    end_time: datetime = Field()

    # Populated automatically; clients never send this field.
    created_at: datetime = Field(default_factory=_utcnow)
