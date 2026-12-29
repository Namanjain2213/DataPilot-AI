
import json
import sys

from contextlib import asynccontextmanager
from typing import Any

from mcp import Client
from mcp.client.stdio import StdioServerParameters

from pydantic import ConfigDict, Field, create_model
from langchain_core.tools import StructuredTool



class StrictStructuredTool(StructuredTool):
    """
    StructuredTool that validates original arguments
    before LangChain processes them.
    """

    def validate_tool_input(self, tool_input):

        # LangGraph may provide a complete ToolCall
        if (
            isinstance(tool_input, dict)
            and tool_input.get("type") == "tool_call"
        ):

            arguments = tool_input.get("args", {})

        else:

            arguments = tool_input

        # Validate original arguments
        if self.args_schema is not None:

            self.args_schema.model_validate(
                arguments
            )

    def invoke(
        self,
        input,
        config=None,
        **kwargs
    ):

        self.validate_tool_input(input)

        return super().invoke(
            input,
            config=config,
            **kwargs
        )

    async def ainvoke(
        self,
        input,
        config=None,
        **kwargs
    ):

        self.validate_tool_input(input)

        return await super().ainvoke(
            input,
            config=config,
            **kwargs
        )

# MCP server configuration
server_params = StdioServerParameters(
    command=sys.executable,
    args=["mcp_server/server.py"]
)


@asynccontextmanager
async def get_mcp_client():
    """
    Maintain a persistent MCP connection for the
    application lifecycle.
    """

    async with Client(server_params) as client:

        print("\nMCP server connected successfully.")

        try:

            yield client

        finally:

            print("\nClosing MCP connection...")


def get_python_type(schema: dict) -> type:
    """
    Convert JSON Schema types into Python types.
    """

    schema_type = schema.get("type", "string")

    type_mapping = {
        "string": str,
        "integer": int,
        "number": float,
        "boolean": bool,
        "object": dict[str, Any],
    }

    # Handle typed arrays
    if schema_type == "array":

        item_schema = schema.get("items", {})

        item_type = (
            get_python_type(item_schema)
            if item_schema
            else Any
        )

        return list[item_type]

    return type_mapping.get(
        schema_type,
        Any
    )


def create_input_schema(tool) -> type:
    """
    Create a strict Pydantic schema from an MCP
    tool's input schema.
    """

    input_schema = (
        getattr(tool, "inputSchema", None)
        or getattr(tool, "input_schema", {})
    )

    properties = input_schema.get(
        "properties", {}
    )

    required_fields = input_schema.get(
        "required", []
    )

    fields = {}

    for field_name, field_schema in properties.items():

        python_type = get_python_type(
            field_schema
        )

        description = field_schema.get(
            "description", ""
        )

        # Required parameters
        if field_name in required_fields:

            fields[field_name] = (
                python_type,
                Field(
                    ...,
                    description=description
                )
            )

        # Optional parameters
        else:

            default_value = field_schema.get(
                "default", None
            )

            fields[field_name] = (
                python_type | None,
                Field(
                    default=default_value,
                    description=description
                )
            )

    # Generate a unique Pydantic model name
    model_name = "".join(
        part.title()
        for part in tool.name.split("_")
    ) + "Input"

    # Enable strict argument validation
    return create_model(
        model_name,
        __config__=ConfigDict(
            extra="forbid",
            strict=True
        ),
        **fields
    )


async def get_mcp_tools(client):
    """
    Discover MCP tools using an existing connection
    and convert them into strictly validated
    LangChain tools.
    """

    tools_result = await client.list_tools()

    langchain_tools = []

    for mcp_tool in tools_result.tools:

        tool_name = mcp_tool.name

        tool_description = (
            mcp_tool.description or ""
        )

        input_schema = create_input_schema(
            mcp_tool
        )

        async def call_mcp_tool(
            _tool_name=tool_name,
            **kwargs
        ):
            """
            Execute an MCP tool using the existing
            persistent client connection.
            """

            result = await client.call_tool(
                _tool_name,
                kwargs
            )

            # Handle MCP execution failures
            if result.is_error:

                raise RuntimeError(
                    f"MCP tool execution failed: "
                    f"{_tool_name}"
                )

            # Return structured content when available
            if result.structured_content is not None:

                return json.dumps(
                    result.structured_content
                )

            # Extract text content
            text_parts = [
                item.text
                for item in result.content
                if hasattr(item, "text")
            ]

            return "\n".join(text_parts)

        # Register strictly validated LangChain tool
        langchain_tool = StrictStructuredTool.from_function(
            coroutine=call_mcp_tool,
            name=tool_name,
            description=tool_description,
            args_schema=input_schema,
            infer_schema=False
        )

        langchain_tools.append(
            langchain_tool
        )

    print(
        f"Discovered {len(langchain_tools)} MCP tools."
    )

    return langchain_tools
