
from langgraph.graph import (
    StateGraph,
    START,
    END
)

from datapilot_ai.state import AgentState

from datapilot_ai.nodes import create_nodes

from datapilot_ai.routing import route_tools


def build_graph(
    checkpointer,
    analytics_tools
):

    agent_node, tool_node = create_nodes(
        analytics_tools
    )

    workflow = StateGraph(
        AgentState
    )

    # Register nodes

    workflow.add_node(
        "agent",
        agent_node
    )

    workflow.add_node(
        "tools",
        tool_node
    )

    # Entry point

    workflow.add_edge(
        START,
        "agent"
    )

    # Conditional routing

    workflow.add_conditional_edges(
        "agent",
        route_tools,
        {
            "tools": "tools",
            END: END
        }
    )

    # Return tool results to the agent

    workflow.add_edge(
        "tools",
        "agent"
    )

    # Enable persistent conversation memory

    return workflow.compile(
        checkpointer=checkpointer
    )
