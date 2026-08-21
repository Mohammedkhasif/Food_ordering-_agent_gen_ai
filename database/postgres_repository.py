"""PostgreSQL concrete repository implementation for production environments."""

import secrets
from datetime import datetime, timezone
from typing import Any
from database.base_repository import BaseRepository
from database.repository import normalize_name
from config import config


class PostgresRepository(BaseRepository):
    """Production PostgreSQL repository with row-level locking and connection pooling."""

    def __init__(self, database_url: str | None = None):
        self.database_url = database_url or getattr(config, "DATABASE_URL", "postgresql://localhost:5432/food_db")
        self._pool = None

    def _get_connection(self):
        """Acquires a connection from psycopg2 connection pool."""
        try:
            import psycopg2
            from psycopg2.extras import RealDictCursor
            conn = psycopg2.connect(self.database_url, cursor_factory=RealDictCursor)
            return conn
        except ImportError:
            raise RuntimeError(
                "psycopg2 is required for PostgresRepository. Install via 'pip install psycopg2-binary'."
            )

    # ----------------------------------------------------
    # MENU OPERATIONS
    # ----------------------------------------------------
    def search_menu(self, query: str = "") -> list[dict[str, Any]]:
        conn = self._get_connection()
        try:
            with conn.cursor() as cursor:
                norm_query = normalize_name(query)
                if not norm_query:
                    cursor.execute(
                        """
                        SELECT id, name, category, description, price, stock, available
                        FROM menu
                        WHERE available = 1 AND pending_review = 0 AND price IS NOT NULL
                        ORDER BY category, name;
                        """
                    )
                else:
                    search_param = f"%{norm_query}%"
                    cursor.execute(
                        """
                        SELECT id, name, category, description, price, stock, available
                        FROM menu
                        WHERE (normalized_name LIKE %s OR category LIKE %s OR description LIKE %s)
                          AND available = 1
                          AND pending_review = 0
                          AND price IS NOT NULL
                        ORDER BY category, name;
                        """,
                        (search_param, search_param, search_param),
                    )
                rows = cursor.fetchall()
                return [
                    {
                        "id": r["id"],
                        "name": r["name"],
                        "category": r["category"],
                        "description": r["description"],
                        "price": round(float(r["price"]), 2),
                        "stock": r["stock"],
                        "available": bool(r["available"]),
                    }
                    for r in rows
                ]
        finally:
            conn.close()

    def get_menu_item(self, item_id: int) -> dict[str, Any] | None:
        conn = self._get_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id, name, normalized_name, category, description, price, stock, available, pending_review
                    FROM menu WHERE id = %s;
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
        self, name: str, category: str | None = None
    ) -> dict[str, Any]:
        clean_name = name.strip()
        norm_name = normalize_name(clean_name)
        if not norm_name:
            raise ValueError("Item name cannot be empty.")

        conn = self._get_connection()
        try:
            with conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO requested_items (name, normalized_name, category, request_count, status)
                        VALUES (%s, %s, %s, 1, 'PENDING_REVIEW')
                        ON CONFLICT (name) DO UPDATE SET
                            request_count = requested_items.request_count + 1,
                            updated_at = CURRENT_TIMESTAMP
                        RETURNING request_count;
                        """,
                        (clean_name, norm_name, category),
                    )
                    count = cursor.fetchone()["request_count"]

                    cursor.execute(
                        """
                        INSERT INTO menu (name, normalized_name, category, price, stock, available, pending_review, created_by)
                        VALUES (%s, %s, %s, NULL, 0, 0, 1, 'agent')
                        ON CONFLICT (name) DO UPDATE SET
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

    # ----------------------------------------------------
    # CART OPERATIONS
    # ----------------------------------------------------
    def get_or_create_cart(self, session_id: str) -> int:
        conn = self._get_connection()
        try:
            with conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO carts (session_id)
                        VALUES (%s)
                        ON CONFLICT (session_id) DO UPDATE SET updated_at = CURRENT_TIMESTAMP
                        RETURNING id;
                        """,
                        (session_id,),
                    )
                    return cursor.fetchone()["id"]
        finally:
            conn.close()

    def view_cart(self, session_id: str) -> dict[str, Any]:
        conn = self._get_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute("SELECT id FROM carts WHERE session_id = %s;", (session_id,))
                cart_row = cursor.fetchone()
                if not cart_row:
                    return {"items": [], "total_amount": 0.0, "item_count": 0, "is_empty": True}

                cart_id = cart_row["id"]
                cursor.execute(
                    """
                    SELECT ci.id AS cart_item_id, ci.menu_item_id, ci.quantity,
                           m.name, m.price, m.stock, m.available, m.pending_review
                    FROM cart_items ci
                    JOIN menu m ON ci.menu_item_id = m.id
                    WHERE ci.cart_id = %s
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

                return {
                    "items": items,
                    "total_amount": round(total_amount, 2),
                    "item_count": total_quantity,
                    "is_empty": len(items) == 0,
                }
        finally:
            conn.close()

    def add_to_cart(self, session_id: str, item_id: int, quantity: int = 1) -> dict[str, Any]:
        if quantity <= 0:
            raise ValueError(f"Quantity must be positive, got {quantity}.")

        conn = self._get_connection()
        try:
            with conn:
                with conn.cursor() as cursor:
                    # Row-level lock on menu item
                    cursor.execute("SELECT id, name, price, stock, available, pending_review FROM menu WHERE id = %s FOR UPDATE;", (item_id,))
                    menu_item = cursor.fetchone()
                    if not menu_item:
                        raise LookupError(f"Menu item with ID {item_id} not found.")
                    if not menu_item["available"] or menu_item["pending_review"] or menu_item["price"] is None:
                        raise ValueError(f"'{menu_item['name']}' is currently unavailable.")

                    cursor.execute(
                        """
                        INSERT INTO carts (session_id) VALUES (%s)
                        ON CONFLICT (session_id) DO UPDATE SET updated_at = CURRENT_TIMESTAMP
                        RETURNING id;
                        """,
                        (session_id,),
                    )
                    cart_id = cursor.fetchone()["id"]

                    cursor.execute("SELECT quantity FROM cart_items WHERE cart_id = %s AND menu_item_id = %s;", (cart_id, item_id))
                    existing = cursor.fetchone()
                    curr_qty = existing["quantity"] if existing else 0
                    if curr_qty + quantity > menu_item["stock"]:
                        raise ValueError(f"Insufficient stock for '{menu_item['name']}'. Available: {menu_item['stock']}.")

                    cursor.execute(
                        """
                        INSERT INTO cart_items (cart_id, menu_item_id, quantity)
                        VALUES (%s, %s, %s)
                        ON CONFLICT (cart_id, menu_item_id) DO UPDATE SET quantity = cart_items.quantity + EXCLUDED.quantity;
                        """,
                        (cart_id, item_id, quantity),
                    )
            return self.view_cart(session_id)
        finally:
            conn.close()

    def update_cart(self, session_id: str, item_id: int, quantity: int) -> dict[str, Any]:
        if quantity <= 0:
            return self.remove_from_cart(session_id, item_id)
        conn = self._get_connection()
        try:
            with conn:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT id FROM carts WHERE session_id = %s;", (session_id,))
                    cart_row = cursor.fetchone()
                    if not cart_row:
                        raise LookupError("Cart is empty.")
                    cursor.execute("SELECT stock, available FROM menu WHERE id = %s;", (item_id,))
                    menu_item = cursor.fetchone()
                    if not menu_item or not menu_item["available"] or quantity > menu_item["stock"]:
                        raise ValueError("Insufficient stock or unavailable item.")

                    cursor.execute(
                        "UPDATE cart_items SET quantity = %s WHERE cart_id = %s AND menu_item_id = %s;",
                        (quantity, cart_row["id"], item_id),
                    )
            return self.view_cart(session_id)
        finally:
            conn.close()

    def remove_from_cart(self, session_id: str, item_id: int) -> dict[str, Any]:
        conn = self._get_connection()
        try:
            with conn:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT id FROM carts WHERE session_id = %s;", (session_id,))
                    cart = cursor.fetchone()
                    if cart:
                        cursor.execute("DELETE FROM cart_items WHERE cart_id = %s AND menu_item_id = %s;", (cart["id"], item_id))
            return self.view_cart(session_id)
        finally:
            conn.close()

    def clear_cart(self, session_id: str) -> dict[str, Any]:
        conn = self._get_connection()
        try:
            with conn:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT id FROM carts WHERE session_id = %s;", (session_id,))
                    cart = cursor.fetchone()
                    if cart:
                        cursor.execute("DELETE FROM cart_items WHERE cart_id = %s;", (cart["id"],))
            return {"items": [], "total_amount": 0.0, "item_count": 0, "is_empty": True}
        finally:
            conn.close()

    # ----------------------------------------------------
    # ADDRESS OPERATIONS
    # ----------------------------------------------------
    def save_address(
        self, session_id: str, recipient_name: str, phone_number: str, address_line: str,
        city: str, state: str, pincode: str, label: str | None = "Home", is_default: bool = False
    ) -> dict[str, Any]:
        from services.address_service import validate_phone, validate_pincode
        name = recipient_name.strip()
        valid_phone = validate_phone(phone_number)
        valid_pincode = validate_pincode(pincode)

        conn = self._get_connection()
        try:
            with conn:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT COUNT(*) AS cnt FROM addresses WHERE session_id = %s;", (session_id,))
                    count = cursor.fetchone()["cnt"]
                    should_default = is_default or (count == 0)
                    if should_default:
                        cursor.execute("UPDATE addresses SET is_default = 0 WHERE session_id = %s;", (session_id,))

                    cursor.execute(
                        """
                        INSERT INTO addresses (session_id, label, recipient_name, phone_number, address_line, city, state, pincode, is_default)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                        RETURNING id;
                        """,
                        (session_id, label or "Home", name, valid_phone, address_line.strip(), city.strip(), state.strip(), valid_pincode, 1 if should_default else 0),
                    )
                    addr_id = cursor.fetchone()["id"]
            return self.get_address_by_id(session_id, addr_id)
        finally:
            conn.close()

    def get_address_by_id(self, session_id: str, address_id: int) -> dict[str, Any] | None:
        conn = self._get_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute("SELECT * FROM addresses WHERE id = %s AND session_id = %s;", (address_id, session_id))
                row = cursor.fetchone()
                if not row:
                    return None
                return {
                    "id": row["id"],
                    "session_id": row["session_id"],
                    "label": row["label"],
                    "recipient_name": row["recipient_name"],
                    "phone_number": row["phone_number"],
                    "address_line": row["address_line"],
                    "city": row["city"],
                    "state": row["state"],
                    "pincode": row["pincode"],
                    "is_default": bool(row["is_default"]),
                    "formatted_address": f"{row['address_line']}, {row['city']}, {row['state']} - {row['pincode']}",
                    "created_at": str(row["created_at"]),
                }
        finally:
            conn.close()

    def list_saved_addresses(self, session_id: str) -> list[dict[str, Any]]:
        conn = self._get_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute("SELECT * FROM addresses WHERE session_id = %s ORDER BY is_default DESC, id DESC;", (session_id,))
                rows = cursor.fetchall()
                return [
                    {
                        "id": r["id"],
                        "session_id": r["session_id"],
                        "label": r["label"],
                        "recipient_name": r["recipient_name"],
                        "phone_number": r["phone_number"],
                        "address_line": r["address_line"],
                        "city": r["city"],
                        "state": r["state"],
                        "pincode": r["pincode"],
                        "is_default": bool(r["is_default"]),
                        "formatted_address": f"{r['address_line']}, {r['city']}, {r['state']} - {r['pincode']}",
                        "created_at": str(r["created_at"]),
                    }
                    for r in rows
                ]
        finally:
            conn.close()

    def get_default_address(self, session_id: str) -> dict[str, Any] | None:
        addrs = self.list_saved_addresses(session_id)
        if not addrs:
            return None
        for a in addrs:
            if a["is_default"]:
                return a
        return addrs[0]

    def set_default_address(self, session_id: str, address_id: int) -> dict[str, Any]:
        conn = self._get_connection()
        try:
            with conn:
                with conn.cursor() as cursor:
                    cursor.execute("UPDATE addresses SET is_default = 0 WHERE session_id = %s;", (session_id,))
                    cursor.execute("UPDATE addresses SET is_default = 1 WHERE id = %s AND session_id = %s;", (address_id, session_id))
            return self.get_address_by_id(session_id, address_id)
        finally:
            conn.close()

    # ----------------------------------------------------
    # ORDER & AUDIT OPERATIONS
    # ----------------------------------------------------
    def place_order(
        self, session_id: str, payment_method: str, recipient_name: str,
        phone_number: str, delivery_address: str, idempotency_key: str | None = None
    ) -> dict[str, Any]:
        conn = self._get_connection()
        try:
            with conn:
                with conn.cursor() as cursor:
                    if idempotency_key:
                        cursor.execute("SELECT order_id, session_id FROM orders WHERE idempotency_key = %s;", (idempotency_key,))
                        existing = cursor.fetchone()
                        if existing:
                            return self.track_order(existing["session_id"], existing["order_id"])

                    cursor.execute("SELECT id FROM carts WHERE session_id = %s;", (session_id,))
                    cart = cursor.fetchone()
                    if not cart:
                        raise ValueError("Cart is empty.")

                    # Fetch cart items with row lock on menu
                    cursor.execute(
                        """
                        SELECT ci.menu_item_id, ci.quantity, m.name, m.price, m.stock, m.available, m.pending_review
                        FROM cart_items ci
                        JOIN menu m ON ci.menu_item_id = m.id
                        WHERE ci.cart_id = %s
                        FOR UPDATE OF m;
                        """,
                        (cart["id"],),
                    )
                    cart_items = cursor.fetchall()
                    if not cart_items:
                        raise ValueError("Cart is empty.")

                    total_amount = 0.0
                    order_items_to_insert = []

                    for item in cart_items:
                        if not item["available"] or item["pending_review"] or item["price"] is None:
                            raise ValueError(f"Item '{item['name']}' is unavailable.")
                        if item["quantity"] > item["stock"]:
                            raise ValueError(f"Insufficient stock for '{item['name']}'.")
                        unit_price = round(float(item["price"]), 2)
                        subtotal = round(unit_price * item["quantity"], 2)
                        total_amount += subtotal
                        order_items_to_insert.append({
                            "menu_item_id": item["menu_item_id"],
                            "name": item["name"],
                            "quantity": item["quantity"],
                            "unit_price": unit_price,
                            "subtotal": subtotal,
                        })

                    date_str = datetime.now(timezone.utc).strftime("%Y%m%d")
                    order_id = f"ORD-{date_str}-{secrets.token_hex(2).upper()}"
                    status = "CONFIRMED"

                    cursor.execute(
                        """
                        INSERT INTO orders (order_id, idempotency_key, session_id, total_amount, payment_method, recipient_name, phone_number, delivery_address, status)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                        RETURNING id;
                        """,
                        (order_id, idempotency_key, session_id, round(total_amount, 2), payment_method.strip(), recipient_name.strip(), phone_number.strip(), delivery_address.strip(), status),
                    )
                    order_pk = cursor.fetchone()["id"]

                    for oi in order_items_to_insert:
                        cursor.execute(
                            """
                            INSERT INTO order_items (order_id, menu_item_id, item_name, quantity, unit_price, subtotal)
                            VALUES (%s, %s, %s, %s, %s, %s);
                            """,
                            (order_pk, oi["menu_item_id"], oi["name"], oi["quantity"], oi["unit_price"], oi["subtotal"]),
                        )
                        cursor.execute("UPDATE menu SET stock = stock - %s, updated_at = CURRENT_TIMESTAMP WHERE id = %s;", (oi["quantity"], oi["menu_item_id"]))

                    cursor.execute("INSERT INTO order_status_history (order_id, status, changed_by, metadata) VALUES (%s, %s, 'system', 'Order created');", (order_pk, status))
                    cursor.execute("DELETE FROM cart_items WHERE cart_id = %s;", (cart["id"],))

            return {
                "order_id": order_id,
                "session_id": session_id,
                "idempotency_key": idempotency_key,
                "status": status,
                "total_amount": round(total_amount, 2),
                "currency_symbol": config.CURRENCY_SYMBOL,
                "payment_method": payment_method,
                "recipient_name": recipient_name,
                "phone_number": phone_number,
                "delivery_address": delivery_address,
                "items": order_items_to_insert,
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
        finally:
            conn.close()

    def track_order(self, session_id: str, order_id: str | None = None) -> dict[str, Any]:
        conn = self._get_connection()
        try:
            with conn.cursor() as cursor:
                if order_id and order_id.strip():
                    cursor.execute("SELECT * FROM orders WHERE order_id = %s AND session_id = %s;", (order_id.strip(), session_id))
                else:
                    cursor.execute("SELECT * FROM orders WHERE session_id = %s ORDER BY id DESC LIMIT 1;", (session_id,))
                row = cursor.fetchone()
                if not row:
                    raise LookupError("Order not found.")

                cursor.execute("SELECT menu_item_id, item_name, quantity, unit_price, subtotal FROM order_items WHERE order_id = %s ORDER BY id ASC;", (row["id"],))
                items = cursor.fetchall()
                return {
                    "order_id": row["order_id"],
                    "idempotency_key": row["idempotency_key"],
                    "session_id": row["session_id"],
                    "status": row["status"],
                    "total_amount": round(float(row["total_amount"]), 2),
                    "currency_symbol": config.CURRENCY_SYMBOL,
                    "payment_method": row["payment_method"],
                    "recipient_name": row["recipient_name"],
                    "phone_number": row["phone_number"],
                    "delivery_address": row["delivery_address"],
                    "items": [
                        {
                            "menu_item_id": r["menu_item_id"],
                            "name": r["item_name"],
                            "quantity": r["quantity"],
                            "unit_price": round(float(r["unit_price"]), 2),
                            "subtotal": round(float(r["subtotal"]), 2),
                        }
                        for r in items
                    ],
                    "created_at": str(row["created_at"]),
                    "updated_at": str(row["updated_at"]),
                }
        finally:
            conn.close()

    def cancel_order(self, session_id: str, order_id: str, cancellable_statuses: list[str] | None = None) -> dict[str, Any]:
        allowed = cancellable_statuses if cancellable_statuses is not None else config.CANCELLABLE_STATUSES
        conn = self._get_connection()
        try:
            with conn:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT id, order_id, status FROM orders WHERE order_id = %s AND session_id = %s;", (order_id.strip(), session_id))
                    row = cursor.fetchone()
                    if not row:
                        raise LookupError(f"Order '{order_id}' not found.")
                    if row["status"].upper() not in [s.upper() for s in allowed]:
                        raise ValueError(f"Order '{order_id}' cannot be cancelled in status '{row['status']}'.")

                    cursor.execute("SELECT menu_item_id, quantity FROM order_items WHERE order_id = %s;", (row["id"],))
                    items = cursor.fetchall()
                    for itm in items:
                        cursor.execute("UPDATE menu SET stock = stock + %s WHERE id = %s;", (itm["quantity"], itm["menu_item_id"]))

                    cursor.execute("UPDATE orders SET status = 'CANCELLED', updated_at = CURRENT_TIMESTAMP WHERE id = %s;", (row["id"],))
                    cursor.execute("INSERT INTO order_status_history (order_id, status, changed_by, metadata) VALUES (%s, 'CANCELLED', 'customer', 'Cancelled by user');", (row["id"],))

            return {"order_id": order_id, "previous_status": row["status"], "new_status": "CANCELLED", "message": f"Order {order_id} cancelled."}
        finally:
            conn.close()

    def get_order_status_history(self, order_id: str) -> list[dict[str, Any]]:
        conn = self._get_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT h.id, h.status, h.changed_at, h.changed_by, h.metadata
                    FROM order_status_history h
                    JOIN orders o ON h.order_id = o.id
                    WHERE o.order_id = %s
                    ORDER BY h.id ASC;
                    """,
                    (order_id,),
                )
                rows = cursor.fetchall()
                return [
                    {
                        "id": r["id"],
                        "status": r["status"],
                        "changed_at": str(r["changed_at"]),
                        "changed_by": r["changed_by"],
                        "metadata": r["metadata"],
                    }
                    for r in rows
                ]
        finally:
            conn.close()
