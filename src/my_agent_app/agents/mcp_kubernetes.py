import os

from langchain_mcp_adapters.client import MultiServerMCPClient

DEFAULT_MCP_URL = "http://localhost:3001/mcp"


async def get_kubernetes_tools():
    url = os.environ.get("MCP_KUBERNETES_URL", DEFAULT_MCP_URL)
    client = MultiServerMCPClient({"kubernetes": {"url": url, "transport": "streamable_http"}})
    return await client.get_tools()
