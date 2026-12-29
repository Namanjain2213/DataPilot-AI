
import asyncio

from pydantic import ValidationError

from datapilot_ai.mcp_adapter import (
    get_mcp_client,
    get_mcp_tools
)


async def main():

    async with get_mcp_client() as client:

        tools = await get_mcp_tools(client)

        tool_map = {
            tool.name: tool
            for tool in tools
        }

        test_cases = [
            (
                "Valid empty arguments",
                "get_total_revenue_tool",
                {},
                True
            ),
            (
                "Invalid extra argument",
                "get_total_revenue_tool",
                {"": ""},
                False
            ),
            (
                "Valid integer argument",
                "get_top_products_tool",
                {"limit": 3},
                True
            ),
            (
                "Invalid string argument",
                "get_top_products_tool",
                {"limit": "3"},
                False
            ),
            (
                "Unexpected extra argument",
                "get_top_products_tool",
                {"limit": 3, "unknown": 10},
                False
            ),
            (
                "Invalid array item",
                "calculate_business_metric_tool",
                {
                    "operation": "ratio",
                    "values": [100, "50"]
                },
                False
            )
        ]

        print("\n========== SCHEMA VALIDATION ==========")

        passed = 0

        for name, tool_name, arguments, expected in test_cases:

            tool = tool_map[tool_name]

            print(f"\nTest: {name}")
            print(f"Tool: {tool_name}")
            print(f"Arguments: {arguments}")

            try:

                validated = tool.args_schema.model_validate(
                    arguments
                )

                accepted = True

                print("Validation: Accepted")
                print(validated.model_dump())

            except ValidationError as error:

                accepted = False

                print("Validation: Rejected")
                print(error)

            if accepted == expected:

                passed += 1
                print("Result: PASSED")

            else:

                print("Result: FAILED")

        print("\n========== TEST SUMMARY ==========")

        print(f"Total tests: {len(test_cases)}")
        print(f"Passed: {passed}")
        print(f"Failed: {len(test_cases) - passed}")

        print("\n========== LANGCHAIN TOOL TEST ==========")

        revenue_tool = tool_map["get_total_revenue_tool"]

        try:

            result = await revenue_tool.ainvoke(
                {"": ""}
            )

            print("Invalid arguments were accepted.")
            print(f"Result: {result}")

        except Exception as error:

            print("Invalid arguments were rejected.")
            print(f"Error Type: {type(error).__name__}")
            print(f"Error: {error}")


if __name__ == "__main__":

    asyncio.run(main())
