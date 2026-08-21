"""Address domain REST endpoints (v1)."""

from flask import Blueprint, request, jsonify, session, g
from services import address_service

addresses_v1_bp = Blueprint("addresses_v1", __name__, url_prefix="/api/v1/addresses")


def _get_session_id() -> str:
    return session.get("session_id", "anonymous_session")


@addresses_v1_bp.route("", methods=["GET"])
def list_addresses():
    """Lists saved addresses for current session."""
    session_id = _get_session_id()
    addresses = address_service.list_saved_addresses(session_id=session_id)
    return jsonify({
        "success": True,
        "data": addresses,
        "error": None,
        "request_id": getattr(g, "request_id", None),
    }), 200


@addresses_v1_bp.route("", methods=["POST"])
def save_address():
    """Saves a new delivery address."""
    session_id = _get_session_id()
    payload = request.get_json() or {}

    try:
        addr = address_service.save_address(
            session_id=session_id,
            recipient_name=payload.get("recipient_name", ""),
            phone_number=payload.get("phone_number", ""),
            address_line=payload.get("address_line", ""),
            city=payload.get("city", ""),
            state=payload.get("state", ""),
            pincode=payload.get("pincode", ""),
            label=payload.get("label", "Home"),
            is_default=payload.get("is_default", False),
        )
        return jsonify({
            "success": True,
            "data": addr,
            "error": None,
            "request_id": getattr(g, "request_id", None),
        }), 201
    except ValueError as e:
        return jsonify({
            "success": False,
            "data": None,
            "error": {"code": "INVALID_ADDRESS", "message": str(e)},
            "request_id": getattr(g, "request_id", None),
        }), 400


@addresses_v1_bp.route("/<int:address_id>/default", methods=["PUT"])
def set_default(address_id: int):
    """Sets address as default."""
    session_id = _get_session_id()
    try:
        addr = address_service.set_default_address(session_id=session_id, address_id=address_id)
        return jsonify({
            "success": True,
            "data": addr,
            "error": None,
            "request_id": getattr(g, "request_id", None),
        }), 200
    except (LookupError, ValueError) as e:
        return jsonify({
            "success": False,
            "data": None,
            "error": {"code": "ADDRESS_NOT_FOUND", "message": str(e)},
            "request_id": getattr(g, "request_id", None),
        }), 404
