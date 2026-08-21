"""Tests for database connection, schema, foreign keys, constraints, and normalization."""

import sqlite3
import pytest
from database.connection import get_db_connection
from database.repository import normalize_name


def test_normalize_name():
    """Verifies string normalization logic across special characters and spacing."""
    assert normalize_name("Chicken Biryani") == "chicken biryani"
    assert normalize_name("Coca-Cola") == "coca cola"
    assert normalize_name("coca_cola") == "coca cola"
    assert normalize_name("  Coke!!  ") == "coke"
    assert normalize_name("Veggie-Delight Burger") == "veggie delight burger"
    assert normalize_name("") == ""


def test_schema_tables_and_indexes_exist(db_conn):
    """Verifies all required tables and indexes are created properly."""
    cursor = db_conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = {row["name"] for row in cursor.fetchall()}

    expected_tables = {
        "menu",
        "requested_items",
        "carts",
        "cart_items",
        "addresses",
        "orders",
        "order_items",
    }
    assert expected_tables.issubset(tables)

    cursor.execute("SELECT name FROM sqlite_master WHERE type='index';")
    indexes = {row["name"] for row in cursor.fetchall()}
    expected_indexes = {
        "idx_menu_normalized_name",
        "idx_requested_items_normalized_name",
        "idx_addresses_session_id",
        "idx_orders_session_id",
    }
    assert expected_indexes.issubset(indexes)


def test_foreign_key_enforcement(db_conn):
    """Verifies foreign key constraints are strictly enforced."""
    cursor = db_conn.cursor()

    # Attempt inserting cart_item with invalid cart_id
    with pytest.raises(sqlite3.IntegrityError):
        cursor.execute(
            "INSERT INTO cart_items (cart_id, menu_item_id, quantity) VALUES (9999, 1, 1);"
        )

    # Attempt inserting cart_item with invalid menu_item_id
    cursor.execute("INSERT INTO carts (session_id) VALUES ('test_sess_fk');")
    cart_id = cursor.lastrowid
    with pytest.raises(sqlite3.IntegrityError):
        cursor.execute(
            f"INSERT INTO cart_items (cart_id, menu_item_id, quantity) VALUES ({cart_id}, 9999, 1);"
        )


def test_cascade_delete_cart(db_conn):
    """Verifies deleting a cart cascades to its cart_items."""
    cursor = db_conn.cursor()
    cursor.execute("INSERT INTO carts (session_id) VALUES ('test_cascade');")
    cart_id = cursor.lastrowid

    # Add item
    cursor.execute(
        "INSERT INTO cart_items (cart_id, menu_item_id, quantity) VALUES (?, 1, 2);",
        (cart_id,),
    )
    assert cursor.execute("SELECT COUNT(*) AS c FROM cart_items WHERE cart_id = ?", (cart_id,)).fetchone()["c"] == 1

    # Delete cart
    cursor.execute("DELETE FROM carts WHERE id = ?;", (cart_id,))
    assert cursor.execute("SELECT COUNT(*) AS c FROM cart_items WHERE cart_id = ?", (cart_id,)).fetchone()["c"] == 0


def test_wal_journal_mode(temp_db):
    """Verifies WAL journal mode is active on file-based DB connections."""
    conn = get_db_connection(temp_db)
    cursor = conn.cursor()
    cursor.execute("PRAGMA journal_mode;")
    mode = cursor.fetchone()[0]
    conn.close()
    assert mode.lower() == "wal"
