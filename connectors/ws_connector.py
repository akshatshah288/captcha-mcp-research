import asyncio
import json
from typing import Any, Dict, List, Optional

import aiohttp


class WsMCPConnector:
    """
    MCP connector over WebSocket:
      - Connect to ws_url
      - Send JSON-RPC frames
      - Receive responses and resolve futures by id
    """

    def __init__(self, ws_url: str, timeout: int = 60):
        self.ws_url = ws_url
        self.timeout = timeout

        self._session: Optional[aiohttp.ClientSession] = None
        self._ws: Optional[aiohttp.ClientWebSocketResponse] = None
        self._reader_task: Optional[asyncio.Task] = None

        self._next_id = 1
        self._pending: Dict[int, asyncio.Future] = {}

        self.available_tools: List[Dict[str, Any]] = []

    async def __aenter__(self) -> "WsMCPConnector":
        self._session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=self.timeout))
        self._ws = await self._session.ws_connect(self.ws_url)
        self._reader_task = asyncio.create_task(self._reader_loop())
        await self._initialize_flow()
        return self

    async def __aexit__(self, exc_type, exc, tb):
        if self._reader_task:
            self._reader_task.cancel()
        if self._ws:
            await self._ws.close()
            self._ws = None
        if self._session:
            await self._session.close()
            self._session = None

    async def _initialize_flow(self):
        await self._rpc("initialize", {
            "protocolVersion": "2024-11-05",
            "clientInfo": {"name": "ws-client", "version": "0.1"},
            "capabilities": {},
        })
        await self._notify("notifications/initialized", {})
        await self.list_tools()

    async def list_tools(self) -> List[Dict[str, Any]]:
        res = await self._rpc("tools/list", {})
        tools = res.get("tools", []) if isinstance(res, dict) else []
        self.available_tools = tools
        return tools

    async def call_tool(self, name: str, arguments: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        res = await self._rpc("tools/call", {"name": name, "arguments": arguments or {}})
        return res if isinstance(res, dict) else {}

    async def _notify(self, method: str, params: Dict[str, Any]):
        assert self._ws
        payload = {"jsonrpc": "2.0", "method": method, "params": params or {}}
        await self._ws.send_str(json.dumps(payload))

    async def _rpc(self, method: str, params: Dict[str, Any]) -> Any:
        assert self._ws

        msg_id = self._next_id
        self._next_id += 1

        fut = asyncio.get_running_loop().create_future()
        self._pending[msg_id] = fut

        payload = {"jsonrpc": "2.0", "id": msg_id, "method": method, "params": params or {}}
        await self._ws.send_str(json.dumps(payload))

        try:
            return await asyncio.wait_for(fut, timeout=self.timeout)
        finally:
            self._pending.pop(msg_id, None)

    async def _reader_loop(self):
        assert self._ws
        async for msg in self._ws:
            if msg.type != aiohttp.WSMsgType.TEXT:
                continue

            try:
                data = json.loads(msg.data)
            except Exception:
                continue

            if isinstance(data, dict) and "id" in data:
                msg_id = data.get("id")
                fut = self._pending.get(msg_id)
                if fut and not fut.done():
                    if "error" in data:
                        fut.set_exception(RuntimeError(str(data["error"])))
                    else:
                        fut.set_result(data.get("result"))