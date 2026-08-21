"""Stateful LangGraph agent graph compilation and execution entrypoint."""

from langgraph.graph import StateGraph, START, END
from agent.state import AgentState
from agent.nodes import agent_node, tool_node, should_continue
from agent.memory import get_checkpointer


def build_graph(checkpointer=None):
    """Constructs and compiles the food ordering agent graph."""
    workflow = StateGraph(AgentState)

    # Nodes
    workflow.add_node("agent", agent_node)
    workflow.add_node("tools", tool_node)

    # Edges
    workflow.add_edge(START, "agent")
    workflow.add_conditional_edges(
        "agent",
        should_continue,
        {
            "tools": "tools",
            "end": END,
        },
    )
    workflow.add_edge("tools", "agent")

    return workflow.compile(checkpointer=checkpointer)


# Singleton graph instance with default persistent checkpointer
checkpointer = get_checkpointer()
food_ordering_agent = build_graph(checkpointer=checkpointer)
