"""Order service managing transactional order placement, tracking, cancellation, and status history."""

from typing import Any
from database.factory import get_repository


def place_order(
    session_id: str,
    payment_method: str,
    recipient_name: str,
    phone_number: str,
    delivery_address: str,
    idempotency_key: str | None = None,
    db_path: str | None = None,
) -> dict[str, Any]:
    """Places an order inside a single atomic transaction with idempotency protection."""
    repo = get_repository(db_path=db_path)
    return repo.place_order(
        session_id=session_id,
        payment_method=payment_method,
        recipient_name=recipient_name,
        phone_number=phone_number,
        delivery_address=delivery_address,
        idempotency_key=idempotency_key,
    )


def track_order(
    session_id: str, order_id: str | None = None, db_path: str | None = None
) -> dict[str, Any]:
    """Tracks current authoritative status of an order for the session."""
    repo = get_repository(db_path=db_path)
    return repo.track_order(session_id=session_id, order_id=order_id)


def cancel_order(
    session_id: str,
    order_id: str,
    cancellable_statuses: list[str] | None = None,
    db_path: str | None = None,
) -> dict[str, Any]:
    """Cancels an order if eligible and restores inventory."""
    repo = get_repository(db_path=db_path)
    return repo.cancel_order(
        session_id=session_id,
        order_id=order_id,
        cancellable_statuses=cancellable_statuses,
    )


def get_order_status_history(
    order_id: str, db_path: str | None = None
) -> list[dict[str, Any]]:
    """Retrieves the complete status transition audit history for an order."""
    repo = get_repository(db_path=db_path)
    return repo.get_order_status_history(order_id=order_id)
