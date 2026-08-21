"""Database connection management for SQLite."""

import sqlite3
import os
from pathlib import Path
from config import config


def get_db_connection(db_path: str | None = None) -> sqlite3.Connection:
    """Creates and configures a SQLite connection.

    Ensures WAL journal mode (for file DBs), enables foreign key enforcement,
    and configures row_factory for dict-like access.
    """
    target_path = db_path if db_path is not None else config.DATABASE_PATH

    # Ensure parent directory exists for file-based DBs
    if target_path != ":memory:":
        parent_dir = Path(target_path).parent
        parent_dir.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(
        target_path,
        check_same_thread=False,
        timeout=30.0,
        isolation_level=None,  # Autocommit mode; explicit transactions managed with BEGIN/COMMIT
    )

    # Configure connection
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # Enable foreign keys
    cursor.execute("PRAGMA foreign_keys = ON;")

    # Enable WAL mode for file-based databases
    if target_path != ":memory:":
        cursor.execute("PRAGMA journal_mode = WAL;")

    cursor.close()
    return conn
