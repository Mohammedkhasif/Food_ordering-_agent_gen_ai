"""Menu domain REST endpoints (v1)."""

from flask import Blueprint, request, jsonify, g
from services import menu_service
from api.monitoring import UNKNOWN_ITEMS_REQUESTED_TOTAL

menu_v1_bp = Blueprint("menu_v1", __name__, url_prefix="/api/v1/menu")


@menu_v1_bp.route("", methods=["GET"])
def list_menu():
    """Lists menu items matching optional query/category."""
    query = request.args.get("query", "")
    items = menu_service.search_menu(query=query)
    return jsonify({
        "success": True,
        "data": items,
        "error": None,
        "request_id": getattr(g, "request_id", None),
    }), 200


@menu_v1_bp.route("/<int:item_id>", methods=["GET"])
def get_item(item_id: int):
    """Retrieves a single menu item by ID."""
    item = menu_service.get_menu_item(item_id=item_id)
    if not item:
        return jsonify({
            "success": False,
            "data": None,
            "error": {"code": "ITEM_NOT_FOUND", "message": f"Menu item {item_id} not found."},
            "request_id": getattr(g, "request_id", None),
        }), 404

    return jsonify({
        "success": True,
        "data": item,
        "error": None,
        "request_id": getattr(g, "request_id", None),
    }), 200


@menu_v1_bp.route("/request-item", methods=["POST"])
def request_item():
    """Logs an unavailable off-menu item."""
    payload = request.get_json() or {}
    name = payload.get("name", "").strip()
    category = payload.get("category")

    if not name:
        return jsonify({
            "success": False,
            "data": None,
            "error": {"code": "INVALID_INPUT", "message": "Item 'name' is required."},
            "request_id": getattr(g, "request_id", None),
        }), 400

    result = menu_service.register_requested_item(name=name, category=category)
    UNKNOWN_ITEMS_REQUESTED_TOTAL.labels(item_name=name).inc()

    return jsonify({
        "success": True,
        "data": result,
        "error": None,
        "request_id": getattr(g, "request_id", None),
    }), 201
