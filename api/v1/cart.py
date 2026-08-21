"""Cart domain REST endpoints (v1)."""

from flask import Blueprint, request, jsonify, session, g
from services import cart_service

cart_v1_bp = Blueprint("cart_v1", __name__, url_prefix="/api/v1/cart")


def _get_session_id() -> str:
    return session.get("session_id", "anonymous_session")


@cart_v1_bp.route("", methods=["GET"])
def get_cart():
    """Retrieves current cart for session."""
    session_id = _get_session_id()
    cart_data = cart_service.view_cart(session_id=session_id)
    return jsonify({
        "success": True,
        "data": cart_data,
        "error": None,
        "request_id": getattr(g, "request_id", None),
    }), 200


@cart_v1_bp.route("/items", methods=["POST"])
def add_item():
    """Adds item to cart."""
    session_id = _get_session_id()
    payload = request.get_json() or {}
    item_id = payload.get("item_id")
    quantity = payload.get("quantity", 1)

    if not item_id or quantity <= 0:
        return jsonify({
            "success": False,
            "data": None,
            "error": {"code": "INVALID_INPUT", "message": "Valid 'item_id' and positive 'quantity' required."},
            "request_id": getattr(g, "request_id", None),
        }), 400

    try:
        cart_data = cart_service.add_to_cart(session_id=session_id, item_id=item_id, quantity=quantity)
        return jsonify({
            "success": True,
            "data": cart_data,
            "error": None,
            "request_id": getattr(g, "request_id", None),
        }), 200
    except (ValueError, LookupError) as e:
        return jsonify({
            "success": False,
            "data": None,
            "error": {"code": "CART_ERROR", "message": str(e)},
            "request_id": getattr(g, "request_id", None),
        }), 400


@cart_v1_bp.route("/items/<int:item_id>", methods=["PUT"])
def update_item(item_id: int):
    """Updates quantity of an item in cart."""
    session_id = _get_session_id()
    payload = request.get_json() or {}
    quantity = payload.get("quantity", 1)

    try:
        cart_data = cart_service.update_cart(session_id=session_id, item_id=item_id, quantity=quantity)
        return jsonify({
            "success": True,
            "data": cart_data,
            "error": None,
            "request_id": getattr(g, "request_id", None),
        }), 200
    except (ValueError, LookupError) as e:
        return jsonify({
            "success": False,
            "data": None,
            "error": {"code": "CART_ERROR", "message": str(e)},
            "request_id": getattr(g, "request_id", None),
        }), 400


@cart_v1_bp.route("/items/<int:item_id>", methods=["DELETE"])
def remove_item(item_id: int):
    """Removes an item from cart."""
    session_id = _get_session_id()
    cart_data = cart_service.remove_from_cart(session_id=session_id, item_id=item_id)
    return jsonify({
        "success": True,
        "data": cart_data,
        "error": None,
        "request_id": getattr(g, "request_id", None),
    }), 200


@cart_v1_bp.route("", methods=["DELETE"])
def clear_cart():
    """Clears entire cart."""
    session_id = _get_session_id()
    cart_data = cart_service.clear_cart(session_id=session_id)
    return jsonify({
        "success": True,
        "data": cart_data,
        "error": None,
        "request_id": getattr(g, "request_id", None),
    }), 200
