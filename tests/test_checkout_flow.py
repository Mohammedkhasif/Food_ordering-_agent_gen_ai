"""End-to-end scripted conversation and workflow tests reproducing §14 dialogues."""

import pytest
from services.menu_service import search_menu, register_requested_item, get_menu_item
from services.cart_service import add_to_cart, view_cart, update_cart, remove_from_cart
from services.address_service import save_address, get_default_address
from services.checkout_service import get_checkout_summary
from services.order_service import place_order, track_order, cancel_order
from database.connection import get_db_connection


def test_dialogue_1_happy_path(temp_db):
    """Dialogue 1: Happy path checkout.
    User: Order a chicken biryani -> Agent: Cart ₹250.00.
    User: yes -> Agent: COD confirm?
    User: yes -> Agent: Saved address confirm?
    User: use saved address -> Agent: Summary & confirm?
    User: yes -> Agent: Order confirmed! Total ₹250.00.
    """
    session_id = "sess_happy_path"

    # Step 0: Pre-save an address for the user
    saved_addr = save_address(
        session_id=session_id,
        recipient_name="Rahul Sharma",
        phone_number="9876543210",
        address_line="Flat 201, Sunset Apartments, 5th Main",
        city="Bengaluru",
        state="Karnataka",
        pincode="560034",
        label="Home",
        is_default=True,
        db_path=temp_db,
    )
    assert saved_addr["is_default"] is True

    # Step 1: User says "Order a chicken biryani"
    biryani_list = search_menu("chicken biryani", db_path=temp_db)
    assert len(biryani_list) >= 1
    biryani = biryani_list[0]
    initial_stock = biryani["stock"]

    cart = add_to_cart(session_id, biryani["id"], 1, db_path=temp_db)
    assert cart["item_count"] == 1
    assert cart["total_amount"] == 250.00
    assert cart["items"][0]["name"] == "Chicken Biryani"

    # Step 2: Payment selection & Address selection
    payment_method = "CASH_ON_DELIVERY"
    default_addr = get_default_address(session_id, db_path=temp_db)
    assert default_addr is not None

    # Step 3: Order Summary review
    summary = get_checkout_summary(
        session_id=session_id,
        address_id=default_addr["id"],
        payment_method=payment_method,
        db_path=temp_db,
    )
    assert summary["ready_for_order"] is True
    assert summary["total_amount"] == 250.00
    assert "Chicken Biryani × 1" in summary["items_summary_text"]

    # Step 4: Final user confirmation -> place_order
    order = place_order(
        session_id=session_id,
        payment_method=payment_method,
        recipient_name=default_addr["recipient_name"],
        phone_number=default_addr["phone_number"],
        delivery_address=default_addr["formatted_address"],
        db_path=temp_db,
    )

    assert order["order_id"].startswith("ORD-")
    assert order["status"] == "CONFIRMED"
    assert order["total_amount"] == 250.00

    # Verify inventory decremented
    updated_biryani = get_menu_item(biryani["id"], db_path=temp_db)
    assert updated_biryani["stock"] == initial_stock - 1

    # Verify cart emptied
    post_cart = view_cart(session_id, db_path=temp_db)
    assert post_cart["is_empty"] is True


def test_dialogue_2_unknown_item(temp_db):
    """Dialogue 2: Unknown item.
    User: Order chicken shawarma
    Agent: Chicken Shawarma is currently unavailable and logged for review. Not added to cart.
    """
    session_id = "sess_unknown_item"

    # Search returns nothing
    search_res = search_menu("chicken shawarma", db_path=temp_db)
    assert len(search_res) == 0

    # Register requested item
    log_res = register_requested_item("Chicken Shawarma", category="Wraps", db_path=temp_db)
    assert log_res["status"] == "PENDING_REVIEW"
    assert log_res["request_count"] == 1

    # Cart remains empty
    cart = view_cart(session_id, db_path=temp_db)
    assert cart["is_empty"] is True


def test_dialogue_3_mixed_available_and_unavailable(temp_db):
    """Dialogue 3: Mixed available/unavailable.
    User: 2 chicken burgers, 1 coke and 1 chicken shawarma
    Agent: Added: 2 × Chicken Burger, 1 × Coke. Total: ₹350.00. Shawarma unavailable.
    """
    session_id = "sess_mixed_order"

    # 1. Process Chicken Burger (₹150.00 * 2 = ₹300.00)
    burger = search_menu("Chicken Burger", db_path=temp_db)[0]
    add_to_cart(session_id, burger["id"], 2, db_path=temp_db)

    # 2. Process Coke (₹50.00 * 1 = ₹50.00)
    coke = search_menu("Coke", db_path=temp_db)[0]
    add_to_cart(session_id, coke["id"], 1, db_path=temp_db)

    # 3. Process Chicken Shawarma (unavailable)
    assert len(search_menu("chicken shawarma", db_path=temp_db)) == 0
    register_requested_item("Chicken Shawarma", db_path=temp_db)

    # Verify cart
    cart = view_cart(session_id, db_path=temp_db)
    assert cart["item_count"] == 3
    assert cart["total_amount"] == 350.00
    assert len(cart["items"]) == 2  # Burger and Coke only


def test_dialogue_4_cart_edit_in_one_turn(temp_db):
    """Dialogue 4: Cart edit in one turn.
    Initial: 2 chicken burgers, 1 coke (Total ₹350.00).
    User: Make the burgers 3 and remove the coke.
    Agent: Updated: 3 × Chicken Burger. Coke removed. Total: ₹450.00.
    """
    session_id = "sess_cart_edit"

    burger = search_menu("Chicken Burger", db_path=temp_db)[0]
    coke = search_menu("Coke", db_path=temp_db)[0]

    # Initial state
    add_to_cart(session_id, burger["id"], 2, db_path=temp_db)
    add_to_cart(session_id, coke["id"], 1, db_path=temp_db)
    assert view_cart(session_id, db_path=temp_db)["total_amount"] == 350.00

    # User edit: update burgers to 3, remove coke
    update_cart(session_id, burger["id"], 3, db_path=temp_db)
    remove_from_cart(session_id, coke["id"], db_path=temp_db)

    # Verify final cart
    final_cart = view_cart(session_id, db_path=temp_db)
    assert len(final_cart["items"]) == 1
    assert final_cart["items"][0]["name"] == "Chicken Burger"
    assert final_cart["items"][0]["quantity"] == 3
    assert final_cart["total_amount"] == 450.00
