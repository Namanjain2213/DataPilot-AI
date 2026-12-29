
import asyncio
import time

from langchain_core.messages import HumanMessage

from datapilot_ai.graph import build_graph
from datapilot_ai.checkpointer import get_checkpointer


async def ask_datapilot(
    question: str,
    thread_id: str = "conversation_1"
):

    start_time = time.perf_counter()

    async with get_checkpointer() as checkpointer:

        datapilot_graph = build_graph(checkpointer)

        config = {
            "configurable": {
                "thread_id": thread_id
            }
        }

        # Retrieve existing conversation state
        previous_state = await datapilot_graph.aget_state(
            config
        )

        previous_messages = previous_state.values.get(
            "messages", []
        )

        previous_message_count = len(previous_messages)

        # Execute the current question
        result = await datapilot_graph.ainvoke(
            {
                "messages": [
                    HumanMessage(content=question)
                ]
            },
            config=config
        )

        # Retrieve only newly generated messages
        new_messages = result["messages"][
            previous_message_count:
        ]

        print("\n========== EXECUTION TRACE ==========")

        tool_count = 0

        for message in new_messages:

            if getattr(message, "tool_calls", None):

                for tool_call in message.tool_calls:

                    tool_count += 1

                    print(
                        f"Tool called: {tool_call['name']}"
                    )

                    print(
                        f"Arguments: {tool_call['args']}"
                    )

            if message.type == "tool":

                print(
                    f"Tool result received: {message.name}"
                )

        if tool_count == 0:
            print("No new MCP tool calls required.")

        elapsed_time = time.perf_counter() - start_time

        print(f"\nTotal tool calls: {tool_count}")
        print(f"Execution time: {elapsed_time:.2f} seconds")

        return result["messages"][-1].content



async def main():

    print("\n========== DATAPILOT AI ==========")

    thread_id = input("Enter Thread ID: ").strip()

    if not thread_id:
        thread_id = "conversation_1"

    while True:

        question = input("\nYou: ").strip()

        if question.lower() in ["exit", "quit"]:

            print("DataPilot AI session closed.")
            break

        if not question:
            continue

        try:

            answer = await ask_datapilot(
                question,
                thread_id=thread_id
            )

            print("\nDataPilot AI:")
            print(answer)

        except Exception as error:

            print("\n========== ERROR ==========")

            print(
                f"Error Type: {type(error).__name__}"
            )

            print(
                "Unable to complete your request."
            )

            print(
                "Please try again or use a new thread "
                "if the problem persists."
            )


if __name__ == "__main__":
    asyncio.run(main())
