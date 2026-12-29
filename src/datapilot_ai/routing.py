from langgraph.graph import END


def route_tools(state):
    """Decide whether to execute a tool or finish the workflow."""

    last_message = state["messages"][-1]

    if last_message.tool_calls:
        return "tools"

    return END