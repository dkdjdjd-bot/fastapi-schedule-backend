"""Shared FastAPI dependencies.

Import and use with ``Depends()`` in route functions::

    from fastapi import Depends
    from sqlmodel import Session
    from app.dependencies import get_session

    def my_route(session: Session = Depends(get_session)):
        ...
"""

# Re-export get_session from the database module so that route files have a
# single, stable import path and the database module can be swapped freely.
from app.core.database import get_session as get_session  # noqa: F401
