"""v1 API Blueprints."""

from api.v1.menu import menu_v1_bp
from api.v1.cart import cart_v1_bp
from api.v1.orders import orders_v1_bp
from api.v1.addresses import addresses_v1_bp
from api.v1.chat import chat_v1_bp

__all__ = [
    "menu_v1_bp",
    "cart_v1_bp",
    "orders_v1_bp",
    "addresses_v1_bp",
    "chat_v1_bp",
]
