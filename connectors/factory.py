# from typing import Any
# from registry import MCPServer
# from mcp_client import MCPConnector  # existing HTTP connector
# from connectors.stdio_connector import StdioMCPConnector
# from connectors.sse_connector import SseMCPConnector
# from connectors.ws_connector import WsMCPConnector


# def make_connector(server: MCPServer, timeout: int = 60) -> Any:
#     """
#     Returns a connector based on server["transport"].
#     - http-jsonrpc -> MCPConnector (aiohttp)
#     - stdio -> StdioMCPConnector (subprocess)
#     """
#     transport = server.get("transport", "http-jsonrpc")

#     if transport == "http-jsonrpc":
#         return MCPConnector(server["base_url"], timeout=timeout)

#     if transport == "stdio":
#         return StdioMCPConnector(
#             command=server["command"],
#             args=server.get("args", []),
#             env=server.get("env", {}),
#             timeout=timeout
#         )
    
#     if transport == "sse":
#         return SseMCPConnector(
#             base_url=server["base_url"],     # POST endpoint (often /mcp)
#             sse_url=server["sse_url"],       # GET endpoint (/sse)
#             timeout=timeout
#         )
    
#     if transport == "websocket":
#         return WsMCPConnector(
#             ws_url=server["ws_url"],
#             timeout=timeout
#         )

#     raise ValueError(f"Unsupported transport: {transport}")






from typing import Any
from registry import MCPServer
from mcp_client import MCPConnector
from connectors.stdio_connector import StdioMCPConnector
from connectors.sse_connector import SseMCPConnector
from connectors.ws_connector import WsMCPConnector


def make_connector(server: MCPServer, timeout: int = 60) -> Any:
    transport = server.get("transport", "http-jsonrpc")

    if transport == "http-jsonrpc":
        return MCPConnector(server["base_url"], timeout=timeout)

    if transport == "stdio":
        return StdioMCPConnector(
            command=server["command"],
            args=server.get("args", []),
            env=server.get("env", {}),
            cwd=server.get("cwd", ""),
            timeout=timeout,
        )

    if transport == "sse":
        return SseMCPConnector(
            base_url=server.get("base_url", ""),
            sse_url=server["sse_url"],
            timeout=timeout,
        )

    if transport == "websocket":
        return WsMCPConnector(
            ws_url=server["ws_url"],
            timeout=timeout,
        )

    raise ValueError(f"Unsupported transport: {transport}")