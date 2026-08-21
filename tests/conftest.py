"""Pytest fixtures for isolating database state per test."""

import os
import tempfile
import pytest
from database.schema import init_db
from database.seed import seed_database
from database.connection import get_db_connection

# Set testing flag
os.environ["TESTING"] = "1"
os.environ["GROQ_API_KEY"] = "test_groq_key_12345"


@pytest.fixture
def temp_db():
    """Provides a fresh, temporary SQLite database with seed data for each test."""
    temp_file = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    temp_path = temp_file.name
    temp_file.close()

    try:
        # Initialize and seed temporary database
        seed_database(db_path=temp_path)
        yield temp_path
    finally:
        # Cleanup file and temporary WAL/journal files
        for ext in ["", "-wal", "-shm", "-journal"]:
            fpath = temp_path + ext
            if os.path.exists(fpath):
                try:
                    os.remove(fpath)
                except OSError:
                    pass


@pytest.fixture
def db_conn(temp_db):
    """Provides a database connection to the temporary database."""
    conn = get_db_connection(temp_db)
    yield conn
    conn.close()
