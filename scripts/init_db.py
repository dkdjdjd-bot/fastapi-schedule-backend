"""Standalone script to initialise the database.

Run from the project root::

    python scripts/init_db.py

This creates all tables defined by SQLModel if they do not already exist.
It is safe to run multiple times (idempotent).
"""

import sys
from pathlib import Path

# Allow imports from the project root when executed directly.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.database import create_db_and_tables  # noqa: E402
from app.core.config import settings                 # noqa: E402


def main() -> None:
    print(f"Initialising database at: {settings.DATABASE_URL}")
    create_db_and_tables()
    print("Done – all tables created (or already exist).")


if __name__ == "__main__":
    main()
