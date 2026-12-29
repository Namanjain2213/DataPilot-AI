
import asyncio

from langchain_core.messages import AIMessage
from langgraph.prebuilt import ToolNode
from langgraph.graph import StateGraph, START, END

from datapilot_ai.state import AgentState
from datapilot_ai.mcp_adapter import (
    get_mcp_client,
    get_mcp_tools
)


def build_test_graph(analytics_tools):
    """
    Create a minimal LangGraph workflow
    for deterministic tool execution testing.
    """

    workflow = StateGraph(AgentState)

    tool_node = ToolNode(
        analytics_tools,
        handle_tool_errors=True
    )

    workflow.add_node("tools", tool_node)

    workflow.add_edge(START, "tools")

    workflow.add_edge("tools", END)

    return workflow.compile()


async def main():

    async with get_mcp_client() as client:

        analytics_tools = await get_mcp_tools(
            client
        )

        test_graph = build_test_graph(
            analytics_tools
        )

        test_cases = [
            (
                "Invalid empty argument",
                "get_total_revenue_tool",
                {"": ""},
                "error"
            ),
            (
                "Corrected empty arguments",
                "get_total_revenue_tool",
                {},
                "success"
            ),
            (
                "Invalid integer type",
                "get_top_products_tool",
                {"limit": "3"},
                "error"
            ),
            (
                "Corrected integer type",
                "get_top_products_tool",
                {"limit": 3},
                "success"
            ),
            (
                "Invalid product limit",
                "get_top_products_tool",
                {"limit": 100},
                "error"
            ),
            (
                "Division by zero",
                "calculate_business_metric_tool",
                {
                    "operation": "ratio",
                    "values": [100, 0]
                },
                "error"
            ),
            (
                "Corrected ratio calculation",
                "calculate_business_metric_tool",
                {
                    "operation": "ratio",
                    "values": [100, 50]
                },
                "success"
            )
        ]

        passed = 0

        print(
            "\n========== TOOL RECOVERY TEST =========="
        )

        for index, test_case in enumerate(
            test_cases, start=1
        ):

            name, tool_name, arguments, expected = test_case

            print(f"\nTest {index}: {name}")
            print(f"Tool: {tool_name}")
            print(f"Arguments: {arguments}")

            message = AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": tool_name,
                        "args": arguments,
                        "id": f"test_call_{index}",
                        "type": "tool_call"
                    }
                ]
            )

            try:

                result = await test_graph.ainvoke(
                    {
                        "messages": [message]
                    }
                )

                tool_message = result["messages"][-1]

                actual = getattr(
                    tool_message,
                    "status",
                    None
                )

                print(f"Expected status: {expected}")
                print(f"Actual status: {actual}")

                print(
                    f"Response: {tool_message.content}"
                )

                if actual == expected:

                    passed += 1

                    print("Result: PASSED")

                else:

                    print("Result: FAILED")

            except Exception as error:

                print("Result: FAILED")

                print(
                    f"Unhandled exception: "
                    f"{type(error).__name__}"
                )

                print(error)

        print(
            "\n========== TEST SUMMARY =========="
        )

        print(f"Total tests: {len(test_cases)}")
        print(f"Passed: {passed}")

        print(
            f"Failed: {len(test_cases) - passed}"
        )


if __name__ == "__main__":

    asyncio.run(main())
