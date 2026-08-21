"""Menu service for searching items and registering unknown requested items."""

from database.connection import get_db_connection
from database.repository import normalize_name


def search_menu(query: str = "", db_path: str | None = None) -> list[dict]:
    """Searches menu items matching a search query.

    Matches query against normalized_name and category.
    Strictly returns only items where available = 1, pending_review = 0, and price IS NOT NULL.
    """
    conn = get_db_connection(db_path)
    try:
        cursor = conn.cursor()
        norm_query = normalize_name(query)

        if not norm_query:
            # If no query provided, list all available menu items
            cursor.execute(
                """
                SELECT id, name, category, description, price, stock, available
                FROM menu
                WHERE available = 1 AND pending_review = 0 AND price IS NOT NULL
                ORDER BY category, name;
                """
            )
        else:
            # Handle common category synonyms
            category_query = norm_query
            if norm_query in ("drink", "drinks"):
                category_query = "beverages"
            elif norm_query in ("dessert", "desserts", "sweet", "sweets"):
                category_query = "desserts & sides"

            search_param = f"%{norm_query}%"
            cat_param = f"%{category_query}%"
            cursor.execute(
                """
                SELECT id, name, category, description, price, stock, available
                FROM menu
                WHERE (normalized_name LIKE ? OR category LIKE ? OR description LIKE ?)
                  AND available = 1
                  AND pending_review = 0
                  AND price IS NOT NULL
                ORDER BY category, name;
                """,
                (search_param, cat_param, search_param),
            )

        rows = cursor.fetchall()
        return [
            {
                "id": row["id"],
                "name": row["name"],
                "category": row["category"],
                "description": row["description"],
                "price": round(float(row["price"]), 2),
                "stock": row["stock"],
                "available": bool(row["available"]),
            }
            for row in rows
        ]
    finally:
        conn.close()


def get_menu_item(item_id: int, db_path: str | None = None) -> dict | None:
    """Retrieves a single menu item by ID."""
    conn = get_db_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id, name, normalized_name, category, description, price, stock, available, pending_review
            FROM menu
            WHERE id = ?;
            """,
            (item_id,),
        )
        row = cursor.fetchone()
        if not row:
            return None

        return {
            "id": row["id"],
            "name": row["name"],
            "normalized_name": row["normalized_name"],
            "category": row["category"],
            "description": row["description"],
            "price": round(float(row["price"]), 2) if row["price"] is not None else None,
            "stock": row["stock"],
            "available": bool(row["available"]),
            "pending_review": bool(row["pending_review"]),
        }
    finally:
        conn.close()


def register_requested_item(
    name: str, category: str | None = None, db_path: str | None = None
) -> dict:
    """Implements the Unknown-Item rule (§7).

    1. Never adds the item to cart or invents price/stock.
    2. Upserts into `requested_items`, incrementing request_count if already exists.
    3. Upserts into `menu` with price = NULL, stock = 0, available = 0, pending_review = 1.
    """
    clean_name = name.strip()
    norm_name = normalize_name(clean_name)
    if not norm_name:
        raise ValueError("Item name cannot be empty.")

    conn = get_db_connection(db_path)
    try:
        cursor = conn.cursor()
        # Check existing in requested_items
        cursor.execute(
            "SELECT id, request_count FROM requested_items WHERE normalized_name = ?;",
            (norm_name,),
        )
        row = cursor.fetchone()

        if row:
            item_id = row["id"]
            new_count = row["request_count"] + 1
            cursor.execute(
                """
                UPDATE requested_items
                SET request_count = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
                """,
                (new_count, item_id),
            )
            count = new_count
        else:
            cursor.execute(
                """
                INSERT INTO requested_items (name, normalized_name, category, request_count, status)
                VALUES (?, ?, ?, 1, 'PENDING_REVIEW');
                """,
                (clean_name, norm_name, category),
            )
            count = 1

        # Also upsert into menu table with available = 0, pending_review = 1
        cursor.execute(
            """
            INSERT INTO menu (name, normalized_name, category, price, stock, available, pending_review, created_by)
            VALUES (?, ?, ?, NULL, 0, 0, 1, 'agent')
            ON CONFLICT(name) DO UPDATE SET
                pending_review = 1,
                updated_at = CURRENT_TIMESTAMP;
            """,
            (clean_name, norm_name, category or "General"),
        )

        return {
            "name": clean_name,
            "normalized_name": norm_name,
            "category": category,
            "request_count": count,
            "status": "PENDING_REVIEW",
            "message": f"'{clean_name}' is currently unavailable and has been logged for review.",
        }
    finally:
        conn.close()
