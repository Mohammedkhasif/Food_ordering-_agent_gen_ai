"""Cart service managing cart items, quantities, and live price/stock validation."""

from database.connection import get_db_connection
from database.repository import transaction


def get_or_create_cart(session_id: str, db_path: str | None = None) -> int:
    """Gets the existing cart_id for session_id or creates a new cart row."""
    if not session_id or not session_id.strip():
        raise ValueError("session_id is required.")

    conn = get_db_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO carts (session_id)
            VALUES (?)
            ON CONFLICT(session_id) DO UPDATE SET updated_at = CURRENT_TIMESTAMP;
            """,
            (session_id,),
        )
        cursor.execute("SELECT id FROM carts WHERE session_id = ?;", (session_id,))
        row = cursor.fetchone()
        return row["id"]
    finally:
        conn.close()


def view_cart(session_id: str, db_path: str | None = None) -> dict:
    """Calculates and returns current cart state with live prices and totals."""
    if not session_id or not session_id.strip():
        raise ValueError("session_id is required.")

    conn = get_db_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM carts WHERE session_id = ?;", (session_id,))
        cart_row = cursor.fetchone()
        if not cart_row:
            return {
                "items": [],
                "total_amount": 0.0,
                "item_count": 0,
                "is_empty": True,
            }

        cart_id = cart_row["id"]
        cursor.execute(
            """
            SELECT ci.id AS cart_item_id, ci.menu_item_id, ci.quantity,
                   m.name, m.price, m.stock, m.available, m.pending_review
            FROM cart_items ci
            JOIN menu m ON ci.menu_item_id = m.id
            WHERE ci.cart_id = ?
            ORDER BY ci.id ASC;
            """,
            (cart_id,),
        )
        rows = cursor.fetchall()

        items = []
        total_amount = 0.0
        total_quantity = 0

        for r in rows:
            unit_price = round(float(r["price"]), 2) if r["price"] is not None else 0.0
            qty = r["quantity"]
            subtotal = round(unit_price * qty, 2)
            total_amount += subtotal
            total_quantity += qty

            items.append(
                {
                    "cart_item_id": r["cart_item_id"],
                    "menu_item_id": r["menu_item_id"],
                    "name": r["name"],
                    "unit_price": unit_price,
                    "quantity": qty,
                    "subtotal": subtotal,
                    "stock": r["stock"],
                    "available": bool(r["available"]) and not bool(r["pending_review"]),
                }
            )

        total_amount = round(total_amount, 2)
        return {
            "items": items,
            "total_amount": total_amount,
            "item_count": total_quantity,
            "is_empty": len(items) == 0,
        }
    finally:
        conn.close()


def add_to_cart(
    session_id: str, item_id: int, quantity: int, db_path: str | None = None
) -> dict:
    """Adds a menu item to the session cart after validating availability and stock."""
    if quantity <= 0:
        raise ValueError(f"Quantity must be a positive integer, got {quantity}.")

    conn = get_db_connection(db_path)
    try:
        with transaction(conn):
            cursor = conn.cursor()
            # 1. Fetch menu item
            cursor.execute(
                """
                SELECT id, name, price, stock, available, pending_review
                FROM menu
                WHERE id = ?;
                """,
                (item_id,),
            )
            menu_item = cursor.fetchone()

            if not menu_item:
                raise LookupError(f"Menu item with ID {item_id} not found.")

            if not menu_item["available"] or menu_item["pending_review"] or menu_item["price"] is None:
                raise ValueError(f"'{menu_item['name']}' is currently unavailable and cannot be added.")

            # 2. Get or create cart
            cursor.execute(
                """
                INSERT INTO carts (session_id)
                VALUES (?)
                ON CONFLICT(session_id) DO UPDATE SET updated_at = CURRENT_TIMESTAMP;
                """,
                (session_id,),
            )
            cursor.execute("SELECT id FROM carts WHERE session_id = ?;", (session_id,))
            cart_id = cursor.fetchone()["id"]

            # 3. Check existing quantity in cart
            cursor.execute(
                "SELECT quantity FROM cart_items WHERE cart_id = ? AND menu_item_id = ?;",
                (cart_id, item_id),
            )
            existing_item = cursor.fetchone()
            current_cart_qty = existing_item["quantity"] if existing_item else 0
            new_total_qty = current_cart_qty + quantity

            # 4. Check stock
            if new_total_qty > menu_item["stock"]:
                raise ValueError(
                    f"Insufficient stock for '{menu_item['name']}'. "
                    f"Available: {menu_item['stock']}, Requested total: {new_total_qty} "
                    f"(already in cart: {current_cart_qty})."
                )

            # 5. Insert or update cart item
            cursor.execute(
                """
                INSERT INTO cart_items (cart_id, menu_item_id, quantity)
                VALUES (?, ?, ?)
                ON CONFLICT(cart_id, menu_item_id) DO UPDATE SET
                    quantity = quantity + excluded.quantity;
                """,
                (cart_id, item_id, quantity),
            )
            cursor.close()

        return view_cart(session_id, db_path=db_path)
    finally:
        conn.close()


def update_cart(
    session_id: str, item_id: int, quantity: int, db_path: str | None = None
) -> dict:
    """Updates the quantity of an item in the cart. If quantity <= 0, removes it."""
    if quantity <= 0:
        return remove_from_cart(session_id, item_id, db_path=db_path)

    conn = get_db_connection(db_path)
    try:
        with transaction(conn):
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM carts WHERE session_id = ?;", (session_id,))
            cart_row = cursor.fetchone()
            if not cart_row:
                raise LookupError("Cart is empty.")

            cart_id = cart_row["id"]

            # Verify item exists in cart
            cursor.execute(
                "SELECT id FROM cart_items WHERE cart_id = ? AND menu_item_id = ?;",
                (cart_id, item_id),
            )
            if not cursor.fetchone():
                raise LookupError(f"Item with ID {item_id} is not in the cart.")

            # Validate stock & availability
            cursor.execute(
                "SELECT name, stock, available, pending_review FROM menu WHERE id = ?;",
                (item_id,),
            )
            menu_item = cursor.fetchone()
            if not menu_item or not menu_item["available"] or menu_item["pending_review"]:
                raise ValueError("Item is unavailable.")

            if quantity > menu_item["stock"]:
                raise ValueError(
                    f"Insufficient stock for '{menu_item['name']}'. "
                    f"Available: {menu_item['stock']}, Requested: {quantity}."
                )

            cursor.execute(
                "UPDATE cart_items SET quantity = ? WHERE cart_id = ? AND menu_item_id = ?;",
                (quantity, cart_id, item_id),
            )
            cursor.close()

        return view_cart(session_id, db_path=db_path)
    finally:
        conn.close()


def remove_from_cart(
    session_id: str, item_id: int, db_path: str | None = None
) -> dict:
    """Removes an item from the session cart."""
    conn = get_db_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM carts WHERE session_id = ?;", (session_id,))
        cart_row = cursor.fetchone()
        if cart_row:
            cart_id = cart_row["id"]
            cursor.execute(
                "DELETE FROM cart_items WHERE cart_id = ? AND menu_item_id = ?;",
                (cart_id, item_id),
            )
        cursor.close()
        return view_cart(session_id, db_path=db_path)
    finally:
        conn.close()


def clear_cart(session_id: str, db_path: str | None = None) -> dict:
    """Empties the session cart."""
    conn = get_db_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM carts WHERE session_id = ?;", (session_id,))
        cart_row = cursor.fetchone()
        if cart_row:
            cart_id = cart_row["id"]
            cursor.execute("DELETE FROM cart_items WHERE cart_id = ?;", (cart_id,))
        cursor.close()
        return {
            "items": [],
            "total_amount": 0.0,
            "item_count": 0,
            "is_empty": True,
        }
    finally:
        conn.close()
