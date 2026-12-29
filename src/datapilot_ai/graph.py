
from langgraph.graph import StateGraph, START, END

from datapilot_ai.state import AgentState
from datapilot_ai.nodes import agent_node, tool_node
from datapilot_ai.routing import route_tools


def build_graph(checkpointer):

    workflow = StateGraph(AgentState)

    workflow.add_node("agent", agent_node)
    workflow.add_node("tools", tool_node)

    workflow.add_edge(START, "agent")

    workflow.add_conditional_edges(
        "agent",
        route_tools,
        {
            "tools": "tools",
            END: END,
        },
    )

    workflow.add_edge("tools", "agent")

    return workflow.compile(checkpointer=checkpointer)
