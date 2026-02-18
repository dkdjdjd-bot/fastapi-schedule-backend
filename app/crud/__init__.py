"""CRUD layer – re-exports sub-modules for convenient access.

Usage::

    from app import crud
    crud.schedule.create_schedule_item(session, payload)
"""

from app.crud import schedule  # noqa: F401
