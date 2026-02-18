"""Database engine, session factory, and table-creation helpers."""

from collections.abc import Generator

from sqlmodel import Session, SQLModel, create_engine

from app.core.config import settings

# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------
# connect_args is required only for SQLite to allow the same connection to be
# used across threads (FastAPI runs handlers in a thread pool).
_sqlite_connect_args = (
    {"check_same_thread": False}
    if settings.DATABASE_URL.startswith("sqlite")
    else {}
)

engine = create_engine(
    settings.DATABASE_URL,
    echo=settings.DATABASE_ECHO,
    connect_args=_sqlite_connect_args,
)


# ---------------------------------------------------------------------------
# Table lifecycle
# ---------------------------------------------------------------------------

def create_db_and_tables() -> None:
    """Create all tables that are registered on SQLModel.metadata.

    Safe to call multiple times – SQLModel/SQLAlchemy uses CREATE TABLE IF NOT
    EXISTS under the hood.
    """
    # Import models here so SQLModel.metadata is fully populated before we
    # call create_all().  The import is intentionally inside the function to
    # avoid circular-import issues at module load time.
    import app.models.schedule  # noqa: F401

    SQLModel.metadata.create_all(engine)


def drop_db_and_tables() -> None:
    """Drop all tables – used exclusively by the test suite for teardown."""
    import app.models.schedule  # noqa: F401

    SQLModel.metadata.drop_all(engine)


# ---------------------------------------------------------------------------
# Session dependency
# ---------------------------------------------------------------------------

def get_session() -> Generator[Session, None, None]:
    """Yield a SQLModel Session; used as a FastAPI dependency.

    Usage in a route::

        def my_route(session: Session = Depends(get_session)):
            ...
    """
    with Session(engine) as session:
        yield session
