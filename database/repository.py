"""Database repository utilities, normalization, and transaction handling."""

import re
import sqlite3
from contextlib import contextmanager
from typing import Generator


def normalize_name(text: str) -> str:
    """Normalizes a name for fuzzy search and uniform matching.

    Lowercases, strips leading/trailing spaces, replaces hyphens/underscores/punctuation
    with spaces, and collapses whitespace into single spaces.
    e.g., 'Coca-Cola' -> 'coca cola', ' Chicken   Biryani! ' -> 'chicken biryani'
    """
    if not text:
        return ""
    # Lowercase
    cleaned = text.lower()
    # Replace non-alphanumeric characters with spaces
    cleaned = re.sub(r"[^a-z0-9]+", " ", cleaned)
    # Collapse multiple whitespaces
    return " ".join(cleaned.split())


@contextmanager
def transaction(conn: sqlite3.Connection) -> Generator[sqlite3.Connection, None, None]:
    """Context manager for SQLite transactions.

    Executes BEGIN IMMEDIATE to lock writer, commits on success, and rolls back on exception.
    """
    cursor = conn.cursor()
    cursor.execute("BEGIN IMMEDIATE;")
    cursor.close()
    try:
        yield conn
        cursor = conn.cursor()
        cursor.execute("COMMIT;")
        cursor.close()
    except Exception:
        cursor = conn.cursor()
        cursor.execute("ROLLBACK;")
        cursor.close()
        raise
