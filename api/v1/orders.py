"""Order domain REST endpoints (v1) with Idempotency support."""

from flask import Blueprint, request, jsonify, session, g
from services import order_service
from api.monitoring import ORDERS_PLACED_TOTAL
from jobs.queue import job_queue
from jobs.tasks import record_order_audit_event, dispatch_order_notification_simulation

orders_v1_bp = Blueprint("orders_v1", __name__, url_prefix="/api/v1/orders")


def _get_session_id() -> str:
    return session.get("session_id", "anonymous_session")


@orders_v1_bp.route("", methods=["POST"])
def create_order():
    """Places an order with idempotency protection."""
    session_id = _get_session_id()
    idempotency_key = request.headers.get("Idempotency-Key")
    payload = request.get_json() or {}

    recipient_name = payload.get("recipient_name", "").strip()
    phone_number = payload.get("phone_number", "").strip()
    delivery_address = payload.get("delivery_address", "").strip()
    payment_method = payload.get("payment_method", "CASH_ON_DELIVERY").strip()

    if not recipient_name or not phone_number or not delivery_address:
        return jsonify({
            "success": False,
            "data": None,
            "error": {"code": "INVALID_INPUT", "message": "recipient_name, phone_number, and delivery_address are required."},
            "request_id": getattr(g, "request_id", None),
        }), 400

    try:
        order = order_service.place_order(
            session_id=session_id,
            payment_method=payment_method,
            recipient_name=recipient_name,
            phone_number=phone_number,
            delivery_address=delivery_address,
            idempotency_key=idempotency_key,
        )
        ORDERS_PLACED_TOTAL.labels(payment_method=payment_method).inc()

        # Enqueue background audit and notification simulation
        job_queue.enqueue(record_order_audit_event, order["order_id"], "ORDER_CREATED", {"session_id": session_id})
        job_queue.enqueue(dispatch_order_notification_simulation, order["order_id"], phone_number, "CONFIRMED")

        return jsonify({
            "success": True,
            "data": order,
            "error": None,
            "request_id": getattr(g, "request_id", None),
        }), 201
    except (ValueError, LookupError) as e:
        return jsonify({
            "success": False,
            "data": None,
            "error": {"code": "ORDER_CREATION_FAILED", "message": str(e)},
            "request_id": getattr(g, "request_id", None),
        }), 400


@orders_v1_bp.route("/<order_id>", methods=["GET"])
def get_order(order_id: str):
    """Tracks order by ID."""
    session_id = _get_session_id()
    try:
        order = order_service.track_order(session_id=session_id, order_id=order_id)
        return jsonify({
            "success": True,
            "data": order,
            "error": None,
            "request_id": getattr(g, "request_id", None),
        }), 200
    except LookupError as e:
        return jsonify({
            "success": False,
            "data": None,
            "error": {"code": "ORDER_NOT_FOUND", "message": str(e)},
            "request_id": getattr(g, "request_id", None),
        }), 404


@orders_v1_bp.route("/<order_id>/cancel", methods=["POST"])
def cancel_order(order_id: str):
    """Cancels order if in cancellable status."""
    session_id = _get_session_id()
    try:
        res = order_service.cancel_order(session_id=session_id, order_id=order_id)
        job_queue.enqueue(record_order_audit_event, order_id, "ORDER_CANCELLED", {"session_id": session_id})
        return jsonify({
            "success": True,
            "data": res,
            "error": None,
            "request_id": getattr(g, "request_id", None),
        }), 200
    except (LookupError, ValueError) as e:
        return jsonify({
            "success": False,
            "data": None,
            "error": {"code": "CANCELLATION_FAILED", "message": str(e)},
            "request_id": getattr(g, "request_id", None),
        }), 400


@orders_v1_bp.route("/<order_id>/history", methods=["GET"])
def get_history(order_id: str):
    """Retrieves order status transition history."""
    history = order_service.get_order_status_history(order_id=order_id)
    return jsonify({
        "success": True,
        "data": history,
        "error": None,
        "request_id": getattr(g, "request_id", None),
    }), 200
