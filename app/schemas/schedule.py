"""Pydantic / SQLModel schemas used for API request and response bodies.

These are *plain* SQLModel classes (``table=False``, the default), so they
carry no database metadata – they exist purely for validation and serialisation.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import field_validator, model_validator
from sqlmodel import Field, SQLModel


# ---------------------------------------------------------------------------
# Shared base (common field definitions & validators)
# ---------------------------------------------------------------------------

class ScheduleItemBase(SQLModel):
    """Fields shared by Create and Read schemas."""

    title: str = Field(
        min_length=1,
        max_length=200,
        description="Short label for the schedule item (1–200 characters).",
    )
    description: Optional[str] = Field(
        default=None,
        max_length=1000,
        description="Optional longer description (up to 1 000 characters).",
    )
    start_time: datetime = Field(
        description="Start of the scheduled block (ISO 8601).",
    )
    end_time: datetime = Field(
        description="End of the scheduled block (ISO 8601). Must be after start_time.",
    )

    @field_validator("end_time")
    @classmethod
    def end_must_be_after_start(cls, end: datetime, info) -> datetime:
        """Reject payloads where end_time ≤ start_time."""
        start = info.data.get("start_time")
        if start is not None and end <= start:
            raise ValueError("end_time must be strictly after start_time.")
        return end


# ---------------------------------------------------------------------------
# Create schema  (POST body)
# ---------------------------------------------------------------------------

class ScheduleItemCreate(ScheduleItemBase):
    """Fields required to create a new schedule item.

    ``id`` and ``created_at`` are intentionally absent; the server generates
    them automatically.
    """

    model_config = {  # type: ignore[assignment]
        "json_schema_extra": {
            "examples": [
                {
                    "title": "Team Standup",
                    "description": "Daily 15-minute sync",
                    "start_time": "2025-06-01T09:00:00",
                    "end_time": "2025-06-01T09:15:00",
                }
            ]
        }
    }


# ---------------------------------------------------------------------------
# Update schema  (PUT body)
# ---------------------------------------------------------------------------

class ScheduleItemUpdate(SQLModel):
    """Partial-update payload.

    Every field is ``Optional`` so the client can send only the fields it
    wants to change. Cross-field time validation is applied in the CRUD layer
    after merging with the existing record.
    """

    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None


# ---------------------------------------------------------------------------
# Read schema  (response body)
# ---------------------------------------------------------------------------

class ScheduleItemRead(ScheduleItemBase):
    """Full schedule item returned by the API (includes server-set fields)."""

    id: UUID
    created_at: datetime
