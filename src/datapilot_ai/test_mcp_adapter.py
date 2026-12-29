
import asyncio

from datapilot_ai.mcp_adapter import get_mcp_tools


async def main():

    tools = await get_mcp_tools()

    print("\n========== LANGCHAIN MCP TOOLS ==========")

    for tool in tools:
        print(f"Tool: {tool.name}")
        print(f"Description: {tool.description}")
        print(f"Input Schema: {tool.args}")
        print("----------------------------------------")

    print("\n========== TEST MCP TOOL ==========")

    top_products_tool = next(
        tool for tool in tools
        if tool.name == "get_top_products_tool"
    )

    result = await top_products_tool.ainvoke({"limit": 3})

    print(result)


if __name__ == "__main__":
    asyncio.run(main())
