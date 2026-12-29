
import asyncio
import sys

from mcp import Client
from mcp.client.stdio import StdioServerParameters


# Configure the MCP server subprocess
server_params = StdioServerParameters(
    command="uv",
    args=[
        "run",
        "python",
        "mcp_server/server.py",
    ],
)


async def main():

    # Connect to the PostgreSQL MCP server
    async with Client(server_params) as client:

        print("Connected to PostgreSQL MCP Server!")

        # Discover available MCP tools
        tools_result = await client.list_tools()

        print("\n========== AVAILABLE MCP TOOLS ==========")

        for tool in tools_result.tools:
            print(f"Tool: {tool.name}")
            print(f"Description: {tool.description}")
            print("----------------------------------------")

        # Test the total revenue tool
        print("\n========== TEST TOOL ==========")

        result = await client.call_tool(
            "get_total_revenue_tool",
            {}
        )

        print("Tool Result:")
        print("Structured Content:", result.structured_content)
        print("Text Content:")

        for item in result.content:
            if hasattr(item, "text"):
                print(item.text)


if __name__ == "__main__":
    asyncio.run(main())
