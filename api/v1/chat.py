"""Conversational AI agent endpoint (v1)."""

import uuid
from flask import Blueprint, request, jsonify, session, g
from langchain_core.messages import HumanMessage
from agent.graph import food_ordering_agent
from agent.observability import get_langfuse_handler
from services import cart_service

chat_v1_bp = Blueprint("chat_v1", __name__, url_prefix="/api/v1/chat")


@chat_v1_bp.route("", methods=["POST"])
def chat():
    """Executes a conversational agent turn."""
    if "session_id" not in session:
        session["session_id"] = str(uuid.uuid4())

    session_id = session["session_id"]
    request_id = getattr(g, "request_id", f"req_{uuid.uuid4()}")

    payload = request.get_json() or {}
    user_message = payload.get("message", "").strip()

    if not user_message:
        return jsonify({
            "success": False,
            "data": None,
            "error": {"code": "EMPTY_MESSAGE", "message": "Message cannot be empty."},
            "request_id": request_id,
        }), 400

    try:
        langfuse_handler = get_langfuse_handler(
            session_id=session_id,
            metadata={"request_id": request_id, "session_id": session_id},
        )

        config_dict = {
            "configurable": {
                "thread_id": session_id,
                "session_id": session_id,
                "request_id": request_id,
            },
            "callbacks": [langfuse_handler] if langfuse_handler else [],
        }

        inputs = {
            "messages": [HumanMessage(content=user_message)],
            "session_id": session_id,
            "user_id": session_id,
            "thread_id": session_id,
        }

        result = food_ordering_agent.invoke(inputs, config=config_dict)
        final_message = result["messages"][-1].content
        cart_state = cart_service.view_cart(session_id=session_id)

        return jsonify({
            "success": True,
            "data": {
                "message": final_message,
                "cart": cart_state,
                "session_id": session_id,
            },
            "error": None,
            "request_id": request_id,
        }), 200

    except Exception as e:
        return jsonify({
            "success": False,
            "data": None,
            "error": {"code": "AGENT_ERROR", "message": str(e)},
            "request_id": request_id,
        }), 500
