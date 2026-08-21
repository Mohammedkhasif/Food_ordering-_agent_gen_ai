"""Flask API layer for Food Ordering AI Agent (with v1 REST APIs & Monitoring)."""

import uuid
import logging
from flask import Flask, render_template, request, jsonify, make_response, g
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage

from config import config, log_safe_config
from database.seed import seed_database
from services import cart_service, menu_service, address_service
from agent.graph import food_ordering_agent
from agent.observability import get_langfuse_handler
from api.middleware import init_middleware
from api.monitoring import monitoring_bp
from api.v1 import menu_v1_bp, cart_v1_bp, orders_v1_bp, addresses_v1_bp, chat_v1_bp

# Configure logging
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("food_ordering_app")
log_safe_config(logger)

# Initialize Flask app
app = Flask(__name__)
app.secret_key = config.FLASK_SECRET_KEY

# Register middleware
init_middleware(app)

# Register Monitoring & Domain v1 Blueprints
app.register_blueprint(monitoring_bp)
app.register_blueprint(menu_v1_bp)
app.register_blueprint(cart_v1_bp)
app.register_blueprint(orders_v1_bp)
app.register_blueprint(addresses_v1_bp)
app.register_blueprint(chat_v1_bp)


def get_or_set_session_id() -> tuple[str, bool]:
    """Retrieves session_id from request cookie or creates a new UUID4."""
    cookie_val = request.cookies.get("session_id")
    if cookie_val and cookie_val.strip():
        return cookie_val.strip(), False
    new_id = str(uuid.uuid4())
    return new_id, True


@app.route("/", methods=["GET"])
def index():
    """Renders the main chat interface and sets session cookie if missing."""
    session_id, is_new = get_or_set_session_id()
    resp = make_response(render_template("index.html", session_id=session_id))
    if is_new:
        resp.set_cookie(
            "session_id",
            session_id,
            httponly=True,
            samesite="Lax",
            max_age=30 * 24 * 3600,
        )
    return resp


@app.route("/api/session", methods=["GET"])
def get_session_details():
    """Returns the current session's cart and saved addresses."""
    session_id, _ = get_or_set_session_id()
    cart = cart_service.view_cart(session_id=session_id)
    addresses = address_service.list_saved_addresses(session_id=session_id)
    return jsonify({
        "session_id": session_id,
        "cart": cart,
        "addresses": addresses,
        "currency_symbol": config.CURRENCY_SYMBOL,
    })


@app.route("/api/menu", methods=["GET"])
def get_menu_items():
    """Returns active menu items grouped by category."""
    items = menu_service.search_menu("")
    return jsonify({"menu": items, "currency_symbol": config.CURRENCY_SYMBOL})


@app.route("/chat", methods=["POST"])
def chat():
    """Handles incoming conversational user messages and invokes the LangGraph agent."""
    session_id, is_new = get_or_set_session_id()
    data = request.get_json(silent=True) or {}
    user_message = data.get("message", "").strip()

    if not user_message:
        return jsonify({"error": "Message cannot be empty."}), 400

    request_id = getattr(g, "request_id", f"req_{uuid.uuid4()}")

    # Build execution config
    callbacks = []
    langfuse_handler = get_langfuse_handler(
        session_id=session_id,
        metadata={"request_id": request_id, "session_id": session_id},
    )
    if langfuse_handler:
        callbacks.append(langfuse_handler)

    run_config = {
        "configurable": {
            "thread_id": session_id,
            "session_id": session_id,
            "request_id": request_id,
            "db_path": config.DATABASE_PATH,
        },
        "callbacks": callbacks,
    }

    try:
        # Run agent turn
        result = food_ordering_agent.invoke(
            {
                "messages": [HumanMessage(content=user_message)],
                "session_id": session_id,
                "user_id": session_id,
                "thread_id": session_id,
            },
            config=run_config,
        )

        messages = result.get("messages", [])
        ai_reply = ""
        card_type = None
        card_data = None

        # Extract latest AI message
        for msg in reversed(messages):
            if isinstance(msg, AIMessage) and msg.content:
                ai_reply = msg.content
                break

        # Check latest tool messages to determine structured cards
        for msg in reversed(messages):
            if isinstance(msg, ToolMessage):
                if msg.name in ("add_to_cart", "update_cart", "remove_from_cart", "view_cart"):
                    card_type = "cart"
                    card_data = cart_service.view_cart(session_id=session_id)
                    break
                elif msg.name == "place_order":
                    card_type = "order_confirmed"
                    card_data = msg.content
                    break
                elif msg.name == "track_order":
                    card_type = "order_tracking"
                    card_data = msg.content
                    break
                elif msg.name == "get_checkout_status":
                    card_type = "checkout_review"
                    card_data = msg.content
                    break

        # Fallback cart state
        current_cart = cart_service.view_cart(session_id=session_id)

        resp_payload = {
            "reply": ai_reply or "I've updated your request.",
            "session_id": session_id,
            "card_type": card_type,
            "card_data": card_data,
            "cart": current_cart,
            "currency_symbol": config.CURRENCY_SYMBOL,
        }

        resp = make_response(jsonify(resp_payload))
        if is_new:
            resp.set_cookie(
                "session_id",
                session_id,
                httponly=True,
                samesite="Lax",
                max_age=30 * 24 * 3600,
            )
        return resp

    except Exception as e:
        logger.exception("Error executing chat turn for session %s: %s", session_id, e)
        return jsonify({
            "error": "An error occurred while processing your message.",
            "details": str(e),
        }), 500


if __name__ == "__main__":
    seed_database()
    app.run(host="0.0.0.0", port=5000, debug=True)
