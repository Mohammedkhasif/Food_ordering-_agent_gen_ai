"""Health and Metrics monitoring endpoints."""

import os
from flask import Blueprint, jsonify, Response, g
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from database.factory import get_repository

monitoring_bp = Blueprint("monitoring", __name__)

# Prometheus metrics definitions
HTTP_REQUESTS_TOTAL = Counter(
    "http_requests_total",
    "Total HTTP requests received",
    ["method", "endpoint", "status"],
)
HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["endpoint"],
)
ORDERS_PLACED_TOTAL = Counter(
    "orders_placed_total",
    "Total orders placed via agent or API",
    ["payment_method"],
)
UNKNOWN_ITEMS_REQUESTED_TOTAL = Counter(
    "unknown_items_requested_total",
    "Total off-menu items logged",
    ["item_name"],
)


@monitoring_bp.route("/health/live", methods=["GET"])
def health_live():
    """Liveness probe: verifies process is running."""
    request_id = getattr(g, "request_id", "req_live")
    return jsonify({
        "status": "UP",
        "service": "food-ordering-ai-agent",
        "request_id": request_id,
    }), 200


@monitoring_bp.route("/health/ready", methods=["GET"])
def health_ready():
    """Readiness probe: verifies database connectivity and core services."""
    request_id = getattr(g, "request_id", "req_ready")
    db_status = "UP"
    details = {}

    try:
        repo = get_repository()
        repo.search_menu("")
        details["database"] = "CONNECTED"
    except Exception as e:
        db_status = "DOWN"
        details["database"] = f"ERROR: {str(e)}"

    status_code = 200 if db_status == "UP" else 503
    return jsonify({
        "status": db_status,
        "details": details,
        "request_id": request_id,
    }), status_code


@monitoring_bp.route("/metrics", methods=["GET"])
def metrics():
    """Exposes Prometheus operational metrics."""
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)
