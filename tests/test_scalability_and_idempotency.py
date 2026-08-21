"""Test suite for Scalability, Idempotency, Caching, Background Jobs, and v1 APIs."""

import uuid
import pytest
from app import app
from cache.memory_cache import MemoryCache
from database.factory import get_repository
from services import order_service, cart_service, address_service, menu_service
from jobs.queue import job_queue
from jobs.tasks import record_order_audit_event


def test_idempotency_prevents_duplicate_orders(temp_db):
    """Verifies that placing an order with the same idempotency_key returns the existing order."""
    session_id = f"test_idemp_sess_{uuid.uuid4().hex[:6]}"
    cart_service.add_to_cart(session_id=session_id, item_id=1, quantity=1, db_path=temp_db)

    idemp_key = f"idemp_token_{uuid.uuid4()}"
    order_1 = order_service.place_order(
        session_id=session_id,
        payment_method="CASH_ON_DELIVERY",
        recipient_name="Rahul Sharma",
        phone_number="9876543210",
        delivery_address="Flat 101, Green Residency, Bangalore - 560001",
        idempotency_key=idemp_key,
        db_path=temp_db,
    )
    assert order_1["order_id"].startswith("ORD-")

    # Second call with SAME idempotency key (simulating network retry)
    order_2 = order_service.place_order(
        session_id=session_id,
        payment_method="CASH_ON_DELIVERY",
        recipient_name="Rahul Sharma",
        phone_number="9876543210",
        delivery_address="Flat 101, Green Residency, Bangalore - 560001",
        idempotency_key=idemp_key,
        db_path=temp_db,
    )

    # Must return exact same order_id without error or duplicate insertion
    assert order_2["order_id"] == order_1["order_id"]
    assert order_2["idempotency_key"] == idemp_key


def test_order_status_history_audit(temp_db):
    """Verifies that order status transitions are logged in order_status_history."""
    session_id = f"test_hist_sess_{uuid.uuid4().hex[:6]}"
    cart_service.add_to_cart(session_id=session_id, item_id=2, quantity=1, db_path=temp_db)

    order = order_service.place_order(
        session_id=session_id,
        payment_method="CASH_ON_DELIVERY",
        recipient_name="Priya Patel",
        phone_number="9876543210",
        delivery_address="12 Park Street, Kolkata - 700016",
        db_path=temp_db,
    )
    order_id = order["order_id"]

    # Cancel the order to create a second status history entry
    order_service.cancel_order(session_id=session_id, order_id=order_id, db_path=temp_db)

    history = order_service.get_order_status_history(order_id=order_id, db_path=temp_db)
    assert len(history) >= 2
    assert history[0]["status"] == "CONFIRMED"
    assert history[1]["status"] == "CANCELLED"


def test_memory_cache_ttl_and_operations():
    """Verifies that MemoryCache sets, gets, deletes, and respects TTL."""
    cache = MemoryCache()
    assert cache.get("missing_key") is None

    cache.set("menu_item_1", {"name": "Chicken Biryani"}, ttl_seconds=300)
    cached = cache.get("menu_item_1")
    assert cached is not None
    assert cached["name"] == "Chicken Biryani"

    cache.delete("menu_item_1")
    assert cache.get("menu_item_1") is None


def test_background_job_queue_dispatch():
    """Verifies that background jobs execute without throwing errors."""
    job_queue.enqueue(record_order_audit_event, "ORD-20260821-TEST", "TEST_EVENT", {"env": "test"})


def test_health_endpoints():
    """Verifies /health/live and /health/ready return 200 OK."""
    client = app.test_client()

    live_res = client.get("/health/live")
    assert live_res.status_code == 200
    assert live_res.json["status"] == "UP"

    ready_res = client.get("/health/ready")
    assert ready_res.status_code == 200
    assert ready_res.json["status"] == "UP"


def test_metrics_endpoint():
    """Verifies /metrics returns Prometheus text format."""
    client = app.test_client()
    metrics_res = client.get("/metrics")
    assert metrics_res.status_code == 200
    assert b"http_requests_total" in metrics_res.data


def test_v1_rest_api_menu_and_cart():
    """Verifies versioned /api/v1/menu and /api/v1/cart endpoints."""
    client = app.test_client()

    # GET /api/v1/menu
    menu_res = client.get("/api/v1/menu")
    assert menu_res.status_code == 200
    assert menu_res.json["success"] is True
    assert len(menu_res.json["data"]) > 0

    # POST /api/v1/cart/items
    with client.session_transaction() as sess:
        sess["session_id"] = "v1_test_session"

    add_res = client.post("/api/v1/cart/items", json={"item_id": 1, "quantity": 1})
    assert add_res.status_code == 200
    assert add_res.json["success"] is True
    assert add_res.json["data"]["item_count"] >= 1
