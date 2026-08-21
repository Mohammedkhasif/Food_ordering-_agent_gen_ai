"""Order service managing transactional order placement, tracking, and cancellation."""

import secrets
from datetime import datetime, timezone
from config import config
from database.connection import get_db_connection
from database.repository import transaction


def generate_order_id() -> str:
    """Generates an authoritative, collision-resistant order ID in Python."""
    date_str = datetime.now(timezone.utc).strftime("%Y%m%d")
    random_hex = secrets.token_hex(2).upper()
    return f"ORD-{date_str}-{random_hex}"


def place_order(
    session_id: str,
    payment_method: str,
    recipient_name: str,
    phone_number: str,
    delivery_address: str,
    db_path: str | None = None,
) -> dict:
    """Places an order inside a single atomic SQLite transaction.

    Validates live stock, snapshots prices/names to order_items,
    decrements stock, and clears the cart. Rolls back entirely on any error.
    """
    if not session_id or not session_id.strip():
        raise ValueError("session_id is required.")
    if not recipient_name or not recipient_name.strip():
        raise ValueError("Recipient name is required.")
    if not phone_number or not phone_number.strip():
        raise ValueError("Phone number is required.")
    if not delivery_address or not delivery_address.strip():
        raise ValueError("Delivery address is required.")

    conn = get_db_connection(db_path)
    try:
        with transaction(conn):
            cursor = conn.cursor()

            # 1. Fetch cart
            cursor.execute("SELECT id FROM carts WHERE session_id = ?;", (session_id,))
            cart_row = cursor.fetchone()
            if not cart_row:
                raise ValueError("Cart is empty.")

            cart_id = cart_row["id"]
            cursor.execute(
                """
                SELECT ci.menu_item_id, ci.quantity, m.name, m.price, m.stock, m.available, m.pending_review
                FROM cart_items ci
                JOIN menu m ON ci.menu_item_id = m.id
                WHERE ci.cart_id = ?;
                """,
                (cart_id,),
            )
            cart_items = cursor.fetchall()

            if not cart_items:
                raise ValueError("Cart is empty.")

            # 2. Re-validate each item and calculate totals in Python
            total_amount = 0.0
            order_items_to_insert = []

            for item in cart_items:
                if not item["available"] or item["pending_review"] or item["price"] is None:
                    raise ValueError(
                        f"Item '{item['name']}' is no longer available. Order cannot be placed."
                    )
                if item["quantity"] > item["stock"]:
                    raise ValueError(
                        f"Insufficient stock for '{item['name']}'. "
                        f"Available: {item['stock']}, in cart: {item['quantity']}."
                    )

                unit_price = round(float(item["price"]), 2)
                subtotal = round(unit_price * item["quantity"], 2)
                total_amount += subtotal

                order_items_to_insert.append(
                    {
                        "menu_item_id": item["menu_item_id"],
                        "name": item["name"],
                        "quantity": item["quantity"],
                        "unit_price": unit_price,
                        "subtotal": subtotal,
                    }
                )

            total_amount = round(total_amount, 2)
            order_id = generate_order_id()
            status = "CONFIRMED"

            # 3. Insert order header
            cursor.execute(
                """
                INSERT INTO orders (
                    order_id, session_id, total_amount, payment_method,
                    recipient_name, phone_number, delivery_address, status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    order_id,
                    session_id,
                    total_amount,
                    payment_method.strip(),
                    recipient_name.strip(),
                    phone_number.strip(),
                    delivery_address.strip(),
                    status,
                ),
            )
            order_pk = cursor.lastrowid

            # 4. Insert snapshot order items and decrement inventory
            for oi in order_items_to_insert:
                cursor.execute(
                    """
                    INSERT INTO order_items (
                        order_id, menu_item_id, item_name, quantity, unit_price, subtotal
                    )
                    VALUES (?, ?, ?, ?, ?, ?);
                    """,
                    (
                        order_pk,
                        oi["menu_item_id"],
                        oi["name"],
                        oi["quantity"],
                        oi["unit_price"],
                        oi["subtotal"],
                    ),
                )
                cursor.execute(
                    """
                    UPDATE menu
                    SET stock = stock - ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?;
                    """,
                    (oi["quantity"], oi["menu_item_id"]),
                )

            # 5. Clear cart
            cursor.execute("DELETE FROM cart_items WHERE cart_id = ?;", (cart_id,))
            cursor.close()

        return {
            "order_id": order_id,
            "session_id": session_id,
            "status": status,
            "total_amount": total_amount,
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


def track_order(
    session_id: str, order_id: str | None = None, db_path: str | None = None
) -> dict:
    """Tracks current authoritative status of an order for the session."""
    if not session_id or not session_id.strip():
        raise ValueError("session_id is required.")

    conn = get_db_connection(db_path)
    try:
        cursor = conn.cursor()
        if order_id and order_id.strip():
            cursor.execute(
                """
                SELECT id, order_id, session_id, total_amount, payment_method,
                       recipient_name, phone_number, delivery_address, status, created_at, updated_at
                FROM orders
                WHERE order_id = ? AND session_id = ?;
                """,
                (order_id.strip(), session_id),
            )
        else:
            # Most recent order for this session
            cursor.execute(
                """
                SELECT id, order_id, session_id, total_amount, payment_method,
                       recipient_name, phone_number, delivery_address, status, created_at, updated_at
                FROM orders
                WHERE session_id = ?
                ORDER BY id DESC LIMIT 1;
                """,
                (session_id,),
            )

        row = cursor.fetchone()
        if not row:
            if order_id:
                raise LookupError(f"Order '{order_id}' was not found for your session.")
            else:
                raise LookupError("You have no past orders in this session.")

        order_pk = row["id"]
        cursor.execute(
            """
            SELECT id, menu_item_id, item_name, quantity, unit_price, subtotal
            FROM order_items
            WHERE order_id = ?
            ORDER BY id ASC;
            """,
            (order_pk,),
        )
        items_rows = cursor.fetchall()
        cursor.close()

        items = [
            {
                "menu_item_id": ir["menu_item_id"],
                "name": ir["item_name"],
                "quantity": ir["quantity"],
                "unit_price": round(float(ir["unit_price"]), 2),
                "subtotal": round(float(ir["subtotal"]), 2),
            }
            for ir in items_rows
        ]

        return {
            "order_id": row["order_id"],
            "session_id": row["session_id"],
            "status": row["status"],
            "total_amount": round(float(row["total_amount"]), 2),
            "currency_symbol": config.CURRENCY_SYMBOL,
            "payment_method": row["payment_method"],
            "recipient_name": row["recipient_name"],
            "phone_number": row["phone_number"],
            "delivery_address": row["delivery_address"],
            "items": items,
            "created_at": str(row["created_at"]),
            "updated_at": str(row["updated_at"]),
        }
    finally:
        conn.close()


def cancel_order(
    session_id: str,
    order_id: str,
    cancellable_statuses: list[str] | None = None,
    db_path: str | None = None,
) -> dict:
    """Cancels an order if it is in an eligible status, and restores item stock."""
    if not session_id or not session_id.strip():
        raise ValueError("session_id is required.")
    if not order_id or not order_id.strip():
        raise ValueError("order_id is required.")

    allowed_statuses = (
        cancellable_statuses
        if cancellable_statuses is not None
        else config.CANCELLABLE_STATUSES
    )

    conn = get_db_connection(db_path)
    try:
        with transaction(conn):
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT id, order_id, session_id, status, total_amount
                FROM orders
                WHERE order_id = ? AND session_id = ?;
                """,
                (order_id.strip(), session_id),
            )
            order_row = cursor.fetchone()
            if not order_row:
                raise LookupError(f"Order '{order_id}' was not found for your session.")

            current_status = order_row["status"].upper()
            if current_status not in [s.upper() for s in allowed_statuses]:
                raise ValueError(
                    f"Order '{order_id}' cannot be cancelled because its current status is '{current_status}'. "
                    f"Only orders with status {allowed_statuses} can be cancelled."
                )

            order_pk = order_row["id"]

            # Fetch order items to restore stock
            cursor.execute(
                "SELECT menu_item_id, quantity FROM order_items WHERE order_id = ?;",
                (order_pk,),
            )
            items = cursor.fetchall()

            for itm in items:
                cursor.execute(
                    """
                    UPDATE menu
                    SET stock = stock + ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?;
                    """,
                    (itm["quantity"], itm["menu_item_id"]),
                )

            # Update order status
            cursor.execute(
                """
                UPDATE orders
                SET status = 'CANCELLED', updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
                """,
                (order_pk,),
            )
            cursor.close()

        return {
            "order_id": order_id,
            "previous_status": current_status,
            "new_status": "CANCELLED",
            "message": f"Order {order_id} has been successfully cancelled and refunded to inventory.",
        }
    finally:
        conn.close()
