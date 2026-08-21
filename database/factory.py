"""Repository factory for resolving active storage backend."""

import os
from database.base_repository import BaseRepository
from database.sqlite_repository import SQLiteRepository
from database.postgres_repository import PostgresRepository
from config import config


def get_repository(db_path: str | None = None) -> BaseRepository:
    """Returns the active repository implementation (SQLite or PostgreSQL)."""
    db_type = os.getenv("DATABASE_TYPE", "sqlite").lower()

    if db_type == "postgres" or db_type == "postgresql":
        db_url = os.getenv("DATABASE_URL")
        return PostgresRepository(database_url=db_url)

    target_path = db_path if db_path is not None else config.DATABASE_PATH
    return SQLiteRepository(db_path=target_path)
