
import asyncio
import time

from langchain_core.messages import (
    HumanMessage,
    AIMessage,
    ToolMessage
)

from langgraph.errors import GraphRecursionError

from datapilot_ai.graph import build_graph

from datapilot_ai.checkpointer import (
    get_checkpointer
)

from datapilot_ai.mcp_adapter import (
    get_mcp_client,
    get_mcp_tools
)


# ==========================================
# CONFIGURATION
# ==========================================

GRAPH_RECURSION_LIMIT = 40

REQUEST_TIMEOUT_SECONDS = 180


# ==========================================
# RESPONSE EXTRACTION
# ==========================================

def extract_response_text(message):

    content = message.content

    if isinstance(content, str):

        return content.strip()

    if isinstance(content, list):

        text_parts = []

        for item in content:

            if isinstance(item, str):

                text_parts.append(item)

            elif isinstance(item, dict):

                if item.get("type") == "text":

                    text_parts.append(
                        item.get("text", "")
                    )

        return "\n".join(
            text_parts
        ).strip()

    return ""


# ==========================================
# EXECUTION TRACE
# ==========================================

def display_execution_trace(
    messages,
    elapsed_time
):

    print(
        "\n========== EXECUTION TRACE =========="
    )

    tool_count = 0

    successful_tools = 0

    failed_tools = 0

    for message in messages:

        if isinstance(message, AIMessage):

            for tool_call in message.tool_calls:

                tool_count += 1

                print(
                    f"Tool called: "
                    f"{tool_call['name']}"
                )

                print(
                    f"Arguments: "
                    f"{tool_call['args']}"
                )

        if isinstance(message, ToolMessage):

            status = getattr(
                message,
                "status",
                None
            )

            if status == "error":

                failed_tools += 1

                print(
                    f"Tool failed: "
                    f"{message.name}"
                )

                print(
                    f"Error: "
                    f"{message.content}"
                )

            else:

                successful_tools += 1

                print(
                    f"Tool result received: "
                    f"{message.name}"
                )

    if tool_count == 0:

        print(
            "No new MCP tool calls required."
        )

    print(
        "\n========== EXECUTION SUMMARY =========="
    )

    print(
        f"Total tool calls: {tool_count}"
    )

    print(
        f"Successful tool results: "
        f"{successful_tools}"
    )

    print(
        f"Failed tool results: {failed_tools}"
    )

    print(
        f"Execution time: "
        f"{elapsed_time:.2f} seconds"
    )


# ==========================================
# AGENT EXECUTION
# ==========================================

async def ask_datapilot(
    question: str,
    datapilot_graph,
    thread_id: str = "conversation_1"
):

    start_time = time.perf_counter()

    config = {
        "configurable": {
            "thread_id": thread_id
        },
        "recursion_limit": GRAPH_RECURSION_LIMIT
    }

    # Retrieve previous conversation state.

    previous_state = await datapilot_graph.aget_state(
        config
    )

    # Avoid silently appending a new request to an
    # unfinished graph execution.

    if previous_state.next:

        return (
            "This conversation has an unfinished "
            "execution. Please restart DataPilot AI "
            "with a new thread ID."
        )

    previous_messages = previous_state.values.get(
        "messages",
        []
    )

    previous_message_count = len(
        previous_messages
    )

    # Execute LangGraph with an overall timeout.

    result = await asyncio.wait_for(
        datapilot_graph.ainvoke(
            {
                "messages": [
                    HumanMessage(
                        content=question
                    )
                ]
            },
            config=config
        ),
        timeout=REQUEST_TIMEOUT_SECONDS
    )

    all_messages = result.get(
        "messages",
        []
    )

    new_messages = all_messages[
        previous_message_count:
    ]

    elapsed_time = (
        time.perf_counter()
        - start_time
    )

    display_execution_trace(
        new_messages,
        elapsed_time
    )

    # Final response validation.

    if not new_messages:

        return (
            "No response was generated. "
            "Please try again."
        )

    final_message = new_messages[-1]

    if not isinstance(
        final_message,
        AIMessage
    ):

        return (
            "The workflow ended without a "
            "complete final answer. "
            "Please try again."
        )

    if final_message.tool_calls:

        return (
            "The workflow ended with unfinished "
            "tool requests. Please try again."
        )

    answer = extract_response_text(
        final_message
    )

    if not answer:

        return (
            "I could not generate a meaningful "
            "response. Please try again."
        )

    return answer


# ==========================================
# ERROR HANDLING
# ==========================================

def display_error(error):

    print(
        "\n========== ERROR =========="
    )

    print(
        f"Error Type: "
        f"{type(error).__name__}"
    )

    status_code = getattr(
        error,
        "status_code",
        None
    )

    if status_code is not None:

        print(
            f"Status Code: {status_code}"
        )

    error_body = getattr(
        error,
        "body",
        None
    )

    if isinstance(error_body, dict):

        details = error_body.get(
            "error",
            error_body
        )

        if isinstance(details, dict):

            print(
                f"Error Code: "
                f"{details.get('code', 'Unknown')}"
            )

    # Avoid printing raw provider error bodies,
    # which may contain request data.


# ==========================================
# APPLICATION
# ==========================================

async def main():

    print(
        "\n========== DATAPILOT AI =========="
    )

    startup_time = time.perf_counter()

    try:

        # Persistent MCP connection.

        async with get_mcp_client() as mcp_client:

            analytics_tools = await get_mcp_tools(
                mcp_client
            )

            # Persistent PostgreSQL checkpointer.

            async with get_checkpointer() as checkpointer:

                print(
                    "PostgreSQL checkpointer initialized."
                )

                datapilot_graph = build_graph(
                    checkpointer,
                    analytics_tools
                )

                print(
                    "LangGraph workflow initialized."
                )

                startup_duration = (
                    time.perf_counter()
                    - startup_time
                )

                print(
                    f"\nStartup time: "
                    f"{startup_duration:.2f} seconds"
                )

                print(
                    "DataPilot AI is ready!"
                )

                thread_id = (
                    await asyncio.to_thread(
                        input,
                        "\nEnter Thread ID: "
                    )
                ).strip()

                if not thread_id:

                    thread_id = "conversation_1"

                while True:

                    question = (
                        await asyncio.to_thread(
                            input,
                            "\nYou: "
                        )
                    ).strip()

                    if question.lower() in [
                        "exit",
                        "quit"
                    ]:

                        print(
                            "\nDataPilot AI session closed."
                        )

                        break

                    if not question:

                        continue

                    try:

                        answer = await ask_datapilot(
                            question=question,
                            datapilot_graph=datapilot_graph,
                            thread_id=thread_id
                        )

                        print(
                            "\nDataPilot AI:"
                        )

                        print(answer)

                    except GraphRecursionError:

                        print(
                            "\nThe maximum workflow "
                            "execution limit was reached."
                        )

                        print(
                            "Please restart with a new "
                            "thread ID and a smaller request."
                        )

                        break

                    except TimeoutError:

                        print(
                            "\nThe request exceeded the "
                            "maximum execution time."
                        )

                        print(
                            "Please restart with a new "
                            "thread ID."
                        )

                        break

                    except Exception as error:

                        display_error(error)

                        print(
                            "\nUnable to complete your request."
                        )

                        print(
                            "Please restart with a new "
                            "thread ID if execution is unfinished."
                        )

                        break

    except Exception as error:

        display_error(error)

        print(
            "\nUnable to initialize or maintain "
            "the DataPilot AI session."
        )


if __name__ == "__main__":

    try:

        asyncio.run(main())

    except KeyboardInterrupt:

        print(
            "\nDataPilot AI stopped."
        )