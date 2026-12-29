
from langchain_core.messages import AIMessage

from langgraph.graph import END


def route_tools(state):
    """
    Route the workflow to tools when the latest
    AIMessage contains valid tool calls.
    """

    messages = state.get("messages", [])

    if not messages:

        return END

    last_message = messages[-1]

    if not isinstance(last_message, AIMessage):

        return END

    if last_message.tool_calls:

        return "tools"

    return END
