"""Database initialization script to create tables and verify connections."""

import sys
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy import inspect

from backend.db.models import (
    Appointment,
    Assessment,
    Conversation,
    KnowledgeChunk,
)
from backend.db.session import Base, engine


def init_database() -> None:
    """Creates all defined tables in the database."""
    print("==================================================")
    print(" CareMindAI - Initializing Database Tables")
    print("==================================================")
    print(f"Target DB URL: {engine.url.render_as_string(hide_password=True)}")

    # Create all tables defined in Base
    Base.metadata.create_all(bind=engine)

    # Inspect and verify created tables
    inspector = inspect(engine)
    tables = inspector.get_table_names()

    print("\nVerified Tables in Database:")
    for tbl in sorted(tables):
        columns = [col["name"] for col in inspector.get_columns(tbl)]
        print(f"  [✓] Table: {tbl:<25} (Columns: {', '.join(columns)})")

    print("\nDatabase initialization completed successfully!")
    print("==================================================")


if __name__ == "__main__":
    init_database()
