"""Checkpointer memory setup for LangGraph agent persistence."""

import sqlite3
from pathlib import Path
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.checkpoint.memory import MemorySaver
from config import config


def get_checkpointer(db_path: str | None = None) -> SqliteSaver | MemorySaver:
    """Returns a SQLite-backed persistent checkpointer.

    Falls back to MemorySaver if ':memory:' is requested.
    """
    target_path = db_path if db_path is not None else config.DATABASE_PATH

    if target_path == ":memory:":
        return MemorySaver()

    # Use dedicated checkpoint DB file to avoid locking primary domain database
    ckpt_path = Path(target_path).parent / "checkpoints.db"
    ckpt_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(ckpt_path), check_same_thread=False)
    saver = SqliteSaver(conn)
    saver.setup()
    return saver
