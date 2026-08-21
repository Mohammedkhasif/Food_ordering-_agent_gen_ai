"""Graph node definitions for the Food Ordering AI Agent."""

from langchain_core.messages import SystemMessage, AIMessage
from langchain_core.runnables import RunnableConfig
from langgraph.prebuilt import ToolNode
from agent.state import AgentState
from agent.prompts import SYSTEM_PROMPT
from tools import ALL_TOOLS
from llm.factory import get_chat_model


def get_llm():
    """Returns configured Chat LLM from factory."""
    return get_chat_model()


# Prebuilt ToolNode executing bound tools
tool_node = ToolNode(ALL_TOOLS)


def agent_node(state: AgentState, config: RunnableConfig | None = None) -> dict:
    """Invokes the LLM with bound tools and conversation history."""
    llm = get_llm()
    model_with_tools = llm.bind_tools(ALL_TOOLS)

    messages = list(state.get("messages", []))
    if not messages or not isinstance(messages[0], SystemMessage):
        messages = [SystemMessage(content=SYSTEM_PROMPT)] + messages

    response = model_with_tools.invoke(messages, config=config)
    return {"messages": [response]}


def should_continue(state: AgentState) -> str:
    """Determines whether to route to tool execution or end the turn."""
    messages = state.get("messages", [])
    if not messages:
        return "end"

    last_message = messages[-1]
    if isinstance(last_message, AIMessage) and last_message.tool_calls:
        return "tools"
    return "end"
