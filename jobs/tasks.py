"""Background job task definitions."""

import logging
from datetime import datetime, timezone

logger = logging.getLogger("background_tasks")


def record_order_audit_event(order_id: str, event_type: str, metadata: dict | None = None) -> None:
    """Async background task recording audit events."""
    logger.info(
        "[AUDIT_JOB] Order %s event '%s' recorded at %s. Metadata: %s",
        order_id,
        event_type,
        datetime.now(timezone.utc).isoformat(),
        metadata,
    )


def dispatch_order_notification_simulation(order_id: str, phone: str, status: str) -> None:
    """Simulates async SMS/push notification dispatch."""
    masked_phone = phone[:2] + "X" * (len(phone) - 4) + phone[-2:] if len(phone) >= 8 else phone
    logger.info(
        "[NOTIFICATION_JOB] Notification sent for order %s to %s. Status: %s",
        order_id,
        masked_phone,
        status,
    )


def aggregate_requested_items_demand(item_name: str, count: int) -> None:
    """Async analytics aggregation for requested items."""
    logger.info("[ANALYTICS_JOB] Item '%s' demand count updated to %d.", item_name, count)
