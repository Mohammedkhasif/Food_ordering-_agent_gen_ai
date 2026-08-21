"""Concurrent load test and benchmark script."""

import sys
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from services import menu_service, cart_service, order_service, address_service
from database.seed import seed_database


def simulate_user_session(user_idx: int) -> dict:
    """Simulates a complete user ordering lifecycle concurrently."""
    session_id = f"load_test_sess_{user_idx}_{uuid.uuid4().hex[:6]}"
    start_time = time.time()

    try:
        # 1. Search Menu
        t0 = time.time()
        menu = menu_service.search_menu("")
        t_menu = (time.time() - t0) * 1000

        # 2. Add to Cart
        t0 = time.time()
        cart_service.add_to_cart(session_id=session_id, item_id=1, quantity=1)
        t_cart = (time.time() - t0) * 1000

        # 3. Save Address
        t0 = time.time()
        addr = address_service.save_address(
            session_id=session_id,
            recipient_name=f"Test User {user_idx}",
            phone_number="9876543210",
            address_line="123 Load Test Road",
            city="Hyderabad",
            state="Telangana",
            pincode="500081",
        )
        t_addr = (time.time() - t0) * 1000

        # 4. Place Order with Idempotency Key
        idemp_key = f"idemp_{uuid.uuid4()}"
        t0 = time.time()
        order = order_service.place_order(
            session_id=session_id,
            payment_method="CASH_ON_DELIVERY",
            recipient_name=addr["recipient_name"],
            phone_number=addr["phone_number"],
            delivery_address=addr["formatted_address"],
            idempotency_key=idemp_key,
        )
        t_order = (time.time() - t0) * 1000

        # 5. Retry same order with same Idempotency Key (should return same order safely)
        t0 = time.time()
        retry_order = order_service.place_order(
            session_id=session_id,
            payment_method="CASH_ON_DELIVERY",
            recipient_name=addr["recipient_name"],
            phone_number=addr["phone_number"],
            delivery_address=addr["formatted_address"],
            idempotency_key=idemp_key,
        )
        t_retry = (time.time() - t0) * 1000

        assert order["order_id"] == retry_order["order_id"]

        total_time = (time.time() - start_time) * 1000
        return {
            "user_idx": user_idx,
            "success": True,
            "total_ms": total_time,
            "menu_ms": t_menu,
            "cart_ms": t_cart,
            "order_ms": t_order,
        }

    except Exception as e:
        total_time = (time.time() - start_time) * 1000
        return {
            "user_idx": user_idx,
            "success": False,
            "error": str(e),
            "total_ms": total_time,
        }


def run_benchmark(num_concurrent_users: int = 20):
    """Runs concurrent load test across thread pool."""
    seed_database()
    print(f"=== Running Concurrency Benchmark ({num_concurrent_users} concurrent users) ===")
    start_all = time.time()

    with ThreadPoolExecutor(max_workers=num_concurrent_users) as executor:
        futures = [executor.submit(simulate_user_session, i) for i in range(num_concurrent_users)]
        results = [f.result() for f in futures]

    total_wall_time = time.time() - start_all
    successes = [r for r in results if r.get("success")]
    failures = [r for r in results if not r.get("success")]

    latencies = sorted([r["total_ms"] for r in successes]) if successes else []
    p50 = latencies[len(latencies) // 2] if latencies else 0
    p95 = latencies[int(len(latencies) * 0.95)] if latencies else 0
    p99 = latencies[int(len(latencies) * 0.99)] if latencies else 0

    throughput = round(len(successes) / total_wall_time, 1)

    print("=" * 50)
    print(f"Total Requests Completed: {len(results)}")
    print(f"Successful: {len(successes)} | Failed: {len(failures)}")
    print(f"Throughput: {throughput} transactions/sec")
    print(f"Latency p50: {p50:.1f}ms | p95: {p95:.1f}ms | p99: {p99:.1f}ms")
    print(f"Total Wall Time: {total_wall_time:.2f}s")
    print("=" * 50)

    if failures:
        print(f"First failure reason: {failures[0].get('error')}")


if __name__ == "__main__":
    run_benchmark(num_concurrent_users=20)
