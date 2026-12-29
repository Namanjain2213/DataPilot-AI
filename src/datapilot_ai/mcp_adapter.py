
import json
from typing import Any

from mcp import Client
from mcp.client.stdio import StdioServerParameters

from pydantic import Field, create_model
from langchain_core.tools import StructuredTool


# MCP server configuration
server_params = StdioServerParameters(
    command="uv",
    args=[
        "run",
        "python",
        "mcp_server/server.py",
    ],
)


def get_python_type(schema: dict) -> type:
    """Convert JSON Schema types into Python types."""

    schema_type = schema.get("type", "string")

    type_mapping = {
        "string": str,
        "integer": int,
        "number": float,
        "boolean": bool,
        "object": dict[str, Any],
        "array": list[Any],
    }

    return type_mapping.get(schema_type, Any)


def create_input_schema(tool) -> type:
    """Create a Pydantic schema from an MCP tool's input schema."""

    input_schema = getattr(
        tool,
        "inputSchema",
        None
    ) or getattr(
        tool,
        "input_schema",
        {}
    )

    properties = input_schema.get("properties", {})
    required_fields = input_schema.get("required", [])

    fields = {}

    for field_name, field_schema in properties.items():

        python_type = get_python_type(field_schema)

        description = field_schema.get("description", "")

        if field_name in required_fields:
            fields[field_name] = (
                python_type,
                Field(..., description=description)
            )
        else:
            default_value = field_schema.get("default", None)

            fields[field_name] = (
                python_type | None,
                Field(default=default_value, description=description)
            )

    model_name = "".join(
        part.title() for part in tool.name.split("_")
    ) + "Input"

    return create_model(model_name, **fields)


async def get_mcp_tools():
    """Discover MCP tools and convert them into LangChain tools."""

    async with Client(server_params) as client:

        tools_result = await client.list_tools()

    langchain_tools = []

    for mcp_tool in tools_result.tools:

        tool_name = mcp_tool.name
        tool_description = mcp_tool.description or ""

        input_schema = create_input_schema(mcp_tool)

        # Create an asynchronous function for each MCP tool
        async def call_mcp_tool(
            _tool_name=tool_name,
            **kwargs
        ):
            async with Client(server_params) as client:

                result = await client.call_tool(
                    _tool_name,
                    kwargs
                )

                if result.is_error:
                    raise RuntimeError(f"MCP tool execution failed: {_tool_name}")

                # Return structured output when available
                if result.structured_content is not None:
                    return json.dumps(result.structured_content)

                # Otherwise return text content
                text_parts = [
                    item.text
                    for item in result.content
                    if hasattr(item, "text")
                ]

                return "\n".join(text_parts)

        langchain_tool = StructuredTool.from_function(
            coroutine=call_mcp_tool,
            name=tool_name,
            description=tool_description,
            args_schema=input_schema,
            infer_schema=False,
        )

        langchain_tools.append(langchain_tool)

    return langchain_tools
