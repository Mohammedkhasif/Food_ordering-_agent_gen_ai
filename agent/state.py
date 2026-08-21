"""State definition for the LangGraph agent."""

from typing import Annotated, TypedDict
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict, total=False):
    """LangGraph agent state container."""
    messages: Annotated[list[BaseMessage], add_messages]
    user_id: str
    session_id: str
    thread_id: str
    checkout_stage: str  # NONE|CART_READY|PAYMENT_REQUIRED|ADDRESS_REQUIRED|RECIPIENT_REQUIRED|REVIEW_REQUIRED|CONFIRMATION_REQUIRED|ORDER_PLACED
    payment_method: str | None
    selected_address_id: int | None
    recipient_name: str | None
    phone_number: str | None
    order_id: str | None
    idempotency_key: str | None
    last_tool_result: dict | None
