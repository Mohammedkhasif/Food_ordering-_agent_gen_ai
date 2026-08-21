"""Unit tests for direct LangChain tool executions and envelope structures."""

import pytest
from tools.menu_tools import search_menu_tool, get_menu_item_tool, register_requested_item_tool
from tools.cart_tools import (
    add_to_cart_tool,
    view_cart_tool,
    update_cart_tool,
    remove_from_cart_tool,
    clear_cart_tool,
)
from tools.address_tools import (
    save_address_tool,
    list_saved_addresses_tool,
    get_default_address_tool,
    set_default_address_tool,
)
from tools.checkout_tools import get_checkout_status_tool, set_payment_method_tool
from tools.order_tools import place_order_tool, track_order_tool, cancel_order_tool


@pytest.fixture
def tool_config(temp_db):
    """Provides a RunnableConfig dict with test session and temp_db path."""
    return {
        "configurable": {
            "session_id": "test_tool_session",
            "db_path": temp_db,
        }
    }


def test_menu_tools_envelopes(tool_config):
    """Tests search_menu, get_menu_item, and register_requested_item tool envelopes."""
    # 1. Search menu
    res = search_menu_tool.invoke({"query": "biryani"}, config=tool_config)
    assert res["success"] is True
    assert res["error"] is None
    assert len(res["data"]) >= 1

    item_id = res["data"][0]["id"]

    # 2. Get menu item
    res_item = get_menu_item_tool.invoke({"item_id": item_id}, config=tool_config)
    assert res_item["success"] is True
    assert res_item["data"]["id"] == item_id

    # 3. Invalid item lookup
    res_inv = get_menu_item_tool.invoke({"item_id": 99999}, config=tool_config)
    assert res_inv["success"] is False
    assert res_inv["error"]["code"] == "ITEM_NOT_FOUND"

    # 4. Register requested item
    res_req = register_requested_item_tool.invoke(
        {"name": "Mutton Seekh Kebab", "category": "Starters"}, config=tool_config
    )
    assert res_req["success"] is True
    assert res_req["data"]["request_count"] == 1


def test_cart_and_checkout_tools(tool_config):
    """Tests cart tools and checkout status envelopes."""
    # Find item
    menu_res = search_menu_tool.invoke({"query": "Chicken Burger"}, config=tool_config)
    burger_id = menu_res["data"][0]["id"]

    # Add to cart
    add_res = add_to_cart_tool.invoke(
        {"item_id": burger_id, "quantity": 2}, config=tool_config
    )
    assert add_res["success"] is True
    assert add_res["data"]["total_amount"] == 300.00

    # View cart
    view_res = view_cart_tool.invoke({}, config=tool_config)
    assert view_res["success"] is True
    assert view_res["data"]["item_count"] == 2

    # Update cart
    update_res = update_cart_tool.invoke(
        {"item_id": burger_id, "quantity": 3}, config=tool_config
    )
    assert update_res["success"] is True
    assert update_res["data"]["total_amount"] == 450.00

    # Address tool
    addr_res = save_address_tool.invoke(
        {
            "recipient_name": "Zara",
            "phone_number": "9988776655",
            "address_line": "12 Silicon Lane",
            "city": "Bengaluru",
            "state": "Karnataka",
            "pincode": "560001",
        },
        config=tool_config,
    )
    assert addr_res["success"] is True
    assert addr_res["data"]["is_default"] is True

    # Checkout status
    chk_res = get_checkout_status_tool.invoke({}, config=tool_config)
    assert chk_res["success"] is True
    assert chk_res["data"]["ready_for_order"] is True
    assert chk_res["data"]["total_amount"] == 450.00

    # Place order tool
    order_res = place_order_tool.invoke(
        {
            "recipient_name": "Zara",
            "phone_number": "9988776655",
            "delivery_address": "12 Silicon Lane, Bengaluru - 560001",
            "payment_method": "CASH_ON_DELIVERY",
        },
        config=tool_config,
    )
    assert order_res["success"] is True
    order_id = order_res["data"]["order_id"]
    assert order_res["data"]["status"] == "CONFIRMED"

    # Track order
    track_res = track_order_tool.invoke({"order_id": order_id}, config=tool_config)
    assert track_res["success"] is True
    assert track_res["data"]["order_id"] == order_id

    # Cancel order
    cancel_res = cancel_order_tool.invoke({"order_id": order_id}, config=tool_config)
    assert cancel_res["success"] is True
    assert cancel_res["data"]["new_status"] == "CANCELLED"
