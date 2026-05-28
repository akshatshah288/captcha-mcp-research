# from typing import TypedDict, List, Dict, Any, Optional

# class MCPTool(TypedDict):
#     name: str
#     schema: Dict[str, Any]

# # class MCPServer(TypedDict):
# #     id: str
# #     base_url: str
# #     auth: Optional[Dict[str, Any]]
# #     tools: List[MCPTool]
# #     tags: List[str]
# #     healthy: bool

# class MCPServer(TypedDict, total=False):
#     id: str
#     transport: str  # "http-jsonrpc" or "stdio"

#     # HTTP transport
#     base_url: str

#     # STDIO transport
#     command: str
#     args: List[str]
#     env: Dict[str, str]
    
#     sse_url: str

#     ws_url: str

#     auth: Optional[Dict[str, Any]]
#     tools: List[MCPTool]
#     tags: List[str]
#     healthy: bool

# class AgentState(TypedDict, total=False):
#     """
#     Shared state passed through the graph.
#     total=False makes every field optional so you can add
#     new ones like `preferred_region` without breaking callers.
#     """
#     task: str
#     targets: List[str]
#     servers: List[MCPServer]
#     shortlist: List[Dict[str, Any]]
#     idx: int
#     attempts: int
#     max_attempts: int
#     last_error: str
#     result: Dict[str, Any]
#     backoff_until: Dict[str, Any]
#     preferred_region: Optional[str]

#     experiment_id: str
#     event_log_path: str
#     attempt_log_path: str
#     attempt_history: List[Dict[str, Any]]
#     selection_debug: Dict[str, Any]




from typing import TypedDict, List, Dict, Any, Optional


class MCPTool(TypedDict):
    name: str
    schema: Dict[str, Any]


class MCPServer(TypedDict, total=False):
    id: str
    transport: str

    base_url: str
    command: str
    args: List[str]
    env: Dict[str, str]
    cwd: str
    sse_url: str
    ws_url: str

    auth: Optional[Dict[str, Any]]
    tools: List[MCPTool]
    tags: List[str]
    healthy: Optional[bool]

    config_file: str
    health_error: str
    health_tool_count: int


class AgentState(TypedDict, total=False):
    task: str
    targets: List[str]
    servers: List[MCPServer]
    shortlist: List[Dict[str, Any]]
    idx: int
    attempts: int
    max_attempts: int
    last_error: str
    result: Dict[str, Any]
    backoff_until: Dict[str, Any]
    preferred_region: Optional[str]

    experiment_id: str
    event_log_path: str
    attempt_log_path: str
    attempt_history: List[Dict[str, Any]]
    selection_debug: Dict[str, Any]