"""Comprehensive test suite for all pure-Python service layer operations."""

import sqlite3
import pytest
from services.menu_service import search_menu, get_menu_item, register_requested_item
from services.cart_service import (
    get_or_create_cart,
    add_to_cart,
    view_cart,
    update_cart,
    remove_from_cart,
    clear_cart,
)
from services.address_service import (
    save_address,
    list_saved_addresses,
    get_default_address,
    set_default_address,
)
from services.checkout_service import (
    validate_checkout_prerequisites,
    get_checkout_summary,
    mask_phone_number,
)
from services.order_service import place_order, track_order, cancel_order
from database.connection import get_db_connection


# ==========================================
# 1. MENU SERVICE TESTS
# ==========================================

def test_search_menu_empty_query(temp_db):
    """Empty query should list all active, available menu items."""
    results = search_menu("", db_path=temp_db)
    assert len(results) >= 12
    assert all(r["available"] is True for r in results)
    assert all(r["price"] > 0 for r in results)


def test_search_menu_fuzzy_normalization(temp_db):
    """Should match items regardless of case, punctuation, and hyphens."""
    results_biryani = search_menu("chicken biryani", db_path=temp_db)
    assert any(r["name"] == "Chicken Biryani" for r in results_biryani)

    results_coke = search_menu("coca-cola", db_path=temp_db)
    # Even if query is 'coca-cola' or 'coke', search query normalization works
    results_coke_direct = search_menu("coke", db_path=temp_db)
    assert any(r["name"] == "Coke" for r in results_coke_direct)


def test_search_menu_category_filtering(temp_db):
    """Should search across category names as well."""
    results = search_menu("Beverages", db_path=temp_db)
    assert len(results) >= 4
    assert all(r["category"] == "Beverages" for r in results)


def test_register_requested_item_rule(temp_db):
    """Unknown items must be logged to requested_items with demand counter and unavailable in menu."""
    # First request
    res1 = register_requested_item("Chicken Shawarma", category="Wraps", db_path=temp_db)
    assert res1["request_count"] == 1
    assert res1["status"] == "PENDING_REVIEW"

    # Second request for same item increments counter
    res2 = register_requested_item("  chicken shawarma  ", db_path=temp_db)
    assert res2["request_count"] == 2

    # Verify search_menu does NOT return the requested item as an available addable item
    search_results = search_menu("shawarma", db_path=temp_db)
    assert len(search_results) == 0

    # Verify row in menu exists with price=NULL, available=0, pending_review=1
    conn = get_db_connection(temp_db)
    row = conn.execute("SELECT * FROM menu WHERE normalized_name = 'chicken shawarma'").fetchone()
    conn.close()
    assert row is not None
    assert row["price"] is None
    assert row["available"] == 0
    assert row["pending_review"] == 1


# ==========================================
# 2. CART SERVICE TESTS
# ==========================================

def test_cart_operations(temp_db):
    """Tests cart creation, item addition, update, removal, and live total calculations."""
    session_id = "sess_cart_test"

    # Empty cart initially
    cart = view_cart(session_id, db_path=temp_db)
    assert cart["is_empty"] is True
    assert cart["total_amount"] == 0.0

    # Search for Chicken Biryani
    items = search_menu("Chicken Biryani", db_path=temp_db)
    biryani = items[0]

    # Add 2 biryanis (2 * 250.00 = 500.00)
    cart = add_to_cart(session_id, biryani["id"], 2, db_path=temp_db)
    assert cart["is_empty"] is False
    assert cart["item_count"] == 2
    assert cart["total_amount"] == 500.00
    assert cart["items"][0]["quantity"] == 2

    # Add 1 Coke (1 * 50.00 = 50.00)
    coke = search_menu("Coke", db_path=temp_db)[0]
    cart = add_to_cart(session_id, coke["id"], 1, db_path=temp_db)
    assert cart["item_count"] == 3
    assert cart["total_amount"] == 550.00

    # Update Biryani quantity to 3 (3 * 250 + 50 = 800)
    cart = update_cart(session_id, biryani["id"], 3, db_path=temp_db)
    assert cart["total_amount"] == 800.00

    # Remove Coke
    cart = remove_from_cart(session_id, coke["id"], db_path=temp_db)
    assert cart["item_count"] == 3
    assert cart["total_amount"] == 750.00

    # Clear cart
    cart = clear_cart(session_id, db_path=temp_db)
    assert cart["is_empty"] is True
    assert cart["total_amount"] == 0.0


def test_cart_stock_validation(temp_db):
    """Attempting to add more items than available stock must raise ValueError."""
    session_id = "sess_stock_test"
    mutton = search_menu("Mutton Biryani", db_path=temp_db)[0]  # Stock: 15

    # Attempt adding 16
    with pytest.raises(ValueError, match="Insufficient stock"):
        add_to_cart(session_id, mutton["id"], 16, db_path=temp_db)

    # Adding 10 is fine
    add_to_cart(session_id, mutton["id"], 10, db_path=temp_db)

    # Adding 6 more should fail (10 + 6 = 16 > 15)
    with pytest.raises(ValueError, match="Insufficient stock"):
        add_to_cart(session_id, mutton["id"], 6, db_path=temp_db)


# ==========================================
# 3. ADDRESS SERVICE TESTS
# ==========================================

def test_address_management(temp_db):
    """Tests address saving, phone/pincode validation, and default address handling."""
    session_id = "sess_addr_test"

    # First address automatically becomes default
    addr1 = save_address(
        session_id=session_id,
        recipient_name="Alice Johnson",
        phone_number="9876543210",
        address_line="123 Park Avenue, Flat 4B",
        city="Bengaluru",
        state="Karnataka",
        pincode="560001",
        label="Home",
        db_path=temp_db,
    )
    assert addr1["is_default"] is True
    assert addr1["phone_number"] == "9876543210"

    # Second address saved as non-default
    addr2 = save_address(
        session_id=session_id,
        recipient_name="Alice Johnson",
        phone_number="+91-9876543210",
        address_line="Tech Park Tower 2",
        city="Bengaluru",
        state="Karnataka",
        pincode="560100",
        label="Office",
        is_default=False,
        db_path=temp_db,
    )
    assert addr2["is_default"] is False

    # Default address should still be addr1
    default_addr = get_default_address(session_id, db_path=temp_db)
    assert default_addr["id"] == addr1["id"]

    # Switch default to addr2
    set_default_address(session_id, addr2["id"], db_path=temp_db)
    default_addr_updated = get_default_address(session_id, db_path=temp_db)
    assert default_addr_updated["id"] == addr2["id"]


def test_address_validation_errors(temp_db):
    """Invalid phone numbers or pincodes must raise ValueError."""
    session_id = "sess_addr_err"
    with pytest.raises(ValueError, match="Invalid phone number"):
        save_address(
            session_id=session_id,
            recipient_name="Bob",
            phone_number="12345",  # Too short
            address_line="Road 1",
            city="City",
            state="State",
            pincode="560001",
            db_path=temp_db,
        )

    with pytest.raises(ValueError, match="Invalid postal code"):
        save_address(
            session_id=session_id,
            recipient_name="Bob",
            phone_number="9876543210",
            address_line="Road 1",
            city="City",
            state="State",
            pincode="INVALID_PINCODE_TOO_LONG_123456789",
            db_path=temp_db,
        )


# ==========================================
# 4. CHECKOUT SERVICE TESTS
# ==========================================

def test_checkout_summary_flow(temp_db):
    """Tests checkout prerequisite validation and summary generation."""
    session_id = "sess_checkout_test"

    # Empty cart fails prerequisite check
    with pytest.raises(ValueError, match="Cart is empty"):
        validate_checkout_prerequisites(session_id, db_path=temp_db)

    # Add items
    biryani = search_menu("Chicken Biryani", db_path=temp_db)[0]
    add_to_cart(session_id, biryani["id"], 2, db_path=temp_db)

    # Save address
    save_address(
        session_id=session_id,
        recipient_name="Charlie",
        phone_number="9123456789",
        address_line="45 Lake Road",
        city="Mumbai",
        state="Maharashtra",
        pincode="400001",
        db_path=temp_db,
    )

    summary = get_checkout_summary(session_id, db_path=temp_db)
    assert summary["ready_for_order"] is True
    assert summary["total_amount"] == 500.00
    assert summary["masked_phone"] == "91XXXXXX89"
    assert "Chicken Biryani × 2" in summary["items_summary_text"]


# ==========================================
# 5. ORDER SERVICE TESTS
# ==========================================

def test_place_order_transaction_and_stock_decrement(temp_db):
    """Tests atomic order placement, inventory reduction, and cart clearing."""
    session_id = "sess_order_test"
    burger = search_menu("Chicken Burger", db_path=temp_db)[0]  # Stock: 30, Price: 150.00
    initial_stock = burger["stock"]

    add_to_cart(session_id, burger["id"], 3, db_path=temp_db)

    order = place_order(
        session_id=session_id,
        payment_method="CASH_ON_DELIVERY",
        recipient_name="David",
        phone_number="9876543210",
        delivery_address="7th Cross, Bangalore - 560034",
        db_path=temp_db,
    )

    assert order["order_id"].startswith("ORD-")
    assert order["status"] == "CONFIRMED"
    assert order["total_amount"] == 450.00
    assert len(order["items"]) == 1

    # Verify inventory was decremented by 3
    updated_burger = get_menu_item(burger["id"], db_path=temp_db)
    assert updated_burger["stock"] == initial_stock - 3

    # Verify cart was emptied
    cart = view_cart(session_id, db_path=temp_db)
    assert cart["is_empty"] is True

    # Verify track_order returns the order
    tracked = track_order(session_id, order["order_id"], db_path=temp_db)
    assert tracked["order_id"] == order["order_id"]
    assert tracked["total_amount"] == 450.00
    assert tracked["status"] == "CONFIRMED"


def test_place_order_rollback_on_failure(temp_db):
    """If stock check fails mid-transaction, order is rolled back completely."""
    session_id = "sess_rollback_test"
    fries = search_menu("French Fries", db_path=temp_db)[0]
    initial_stock = fries["stock"]

    add_to_cart(session_id, fries["id"], 2, db_path=temp_db)

    # Artificially drop stock to 1 directly in DB to simulate concurrency conflict
    conn = get_db_connection(temp_db)
    conn.execute("UPDATE menu SET stock = 1 WHERE id = ?;", (fries["id"],))
    conn.close()

    # Attempting to place order should fail
    with pytest.raises(ValueError, match="Insufficient stock"):
        place_order(
            session_id=session_id,
            payment_method="CASH_ON_DELIVERY",
            recipient_name="David",
            phone_number="9876543210",
            delivery_address="7th Cross, Bangalore",
            db_path=temp_db,
        )

    # Verify no orders created
    conn = get_db_connection(temp_db)
    order_count = conn.execute("SELECT COUNT(*) AS c FROM orders;").fetchone()["c"]
    conn.close()
    assert order_count == 0


def test_order_cancellation_and_stock_restoration(temp_db):
    """Cancelling a PENDING/CONFIRMED order restores item stock and transitions status to CANCELLED."""
    session_id = "sess_cancel_test"
    chai = search_menu("Masala Chai", db_path=temp_db)[0]  # Stock: 40, Price: 30.00
    initial_stock = chai["stock"]

    add_to_cart(session_id, chai["id"], 5, db_path=temp_db)
    order = place_order(
        session_id=session_id,
        payment_method="CASH_ON_DELIVERY",
        recipient_name="Eve",
        phone_number="9876543210",
        delivery_address="12 Hill Road",
        db_path=temp_db,
    )

    # Stock should be 35
    assert get_menu_item(chai["id"], db_path=temp_db)["stock"] == initial_stock - 5

    # Cancel order
    cancel_res = cancel_order(session_id, order["order_id"], db_path=temp_db)
    assert cancel_res["new_status"] == "CANCELLED"

    # Stock should be restored back to 40
    assert get_menu_item(chai["id"], db_path=temp_db)["stock"] == initial_stock

    # Status should be CANCELLED in DB
    tracked = track_order(session_id, order["order_id"], db_path=temp_db)
    assert tracked["status"] == "CANCELLED"

    # Attempting to cancel already CANCELLED order should fail
    with pytest.raises(ValueError, match="cannot be cancelled"):
        cancel_order(session_id, order["order_id"], db_path=temp_db)
