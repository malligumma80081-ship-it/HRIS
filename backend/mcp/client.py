
from mcp import Client

from backend.mcp.healthcare_server import mcp

ALLOWED_MCP_TOOLS = {
    "healthcare_report_search",
    "healthcare_knowledge_search",
    "healthcare_report_summary",
    "healthcare_patient_explanation_draft",
}

async def discover_tools():
    """Discover tools exposed by the MCP server."""

    async with Client(mcp) as client:
        result = await client.list_tools()

        return [
            {
                "name": tool.name,
                "description": tool.description,
            }
            for tool in result.tools
        ]

async def call_healthcare_tool(
    tool_name: str,
    arguments: dict,
):
    """Call an allowlisted tool through the MCP client."""

    if tool_name not in ALLOWED_MCP_TOOLS:
        raise ValueError("MCP tool is not allowlisted")

    async with Client(mcp) as client:
        result = await client.call_tool(
            tool_name,
            arguments,
        )

    if result.is_error:
        raise RuntimeError("MCP tool execution failed")

    if result.structured_content is not None:
        return result.structured_content

    return {
        "content": [
            getattr(item, "text", "")
            for item in result.content
        ]
    }