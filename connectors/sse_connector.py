import asyncio
import json
import re
from typing import Any, Dict, List, Optional, Tuple

import aiohttp


class SseMCPConnector:
    """
    MCP connector with:
      - POST JSON-RPC requests (base_url, e.g. http://localhost:8931/mcp)
      - SSE stream for receiving responses/events (sse_url, e.g. http://localhost:8931/sse)

    This is "true SSE transport" support (long-lived stream).
    """

    PROTO_CANDIDATES: Tuple[str, ...] = ("2024-11-05", "2025-06-18")

    def __init__(self, base_url: str, sse_url: str, timeout: int = 60):
        self.base_url = base_url.rstrip("/")
        self.sse_url = sse_url.rstrip("/")
        self.timeout = timeout

        self._session: Optional[aiohttp.ClientSession] = None
        self._protocol: Optional[str] = None
        self._session_id: Optional[str] = None

        self.available_tools: List[Dict[str, Any]] = []

        self._pending: Dict[int, asyncio.Future] = {}
        self._next_id = 1
        self._sse_task: Optional[asyncio.Task] = None
        self._stop = asyncio.Event()

    async def __aenter__(self) -> "SseMCPConnector":
        self._session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=self.timeout))
        await self._initialize_flow()
        self._sse_task = asyncio.create_task(self._sse_reader_loop())
        return self

    async def __aexit__(self, exc_type, exc, tb):
        self._stop.set()
        if self._sse_task:
            self._sse_task.cancel()
        if self._session:
            await self._session.close()
            self._session = None

    # ---------------- Public API ----------------

    async def list_tools(self) -> List[Dict[str, Any]]:
        res = await self._rpc("tools/list", {})
        tools = res.get("tools", []) if isinstance(res, dict) else []
        self.available_tools = tools
        return tools

    async def call_tool(self, name: str, arguments: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        res = await self._rpc("tools/call", {"name": name, "arguments": arguments or {}})
        return res if isinstance(res, dict) else {}

    # ---------------- Core flow ----------------

    async def _initialize_flow(self):
        proto, sid = await self._initialize_negotiate()
        self._protocol = proto
        self._session_id = sid
        await self._notify_initialized()
        await self.list_tools()

    async def _initialize_negotiate(self) -> Tuple[str, Optional[str]]:
        assert self._session

        for proto in self.PROTO_CANDIDATES:
            payload = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": proto,
                    "clientInfo": {"name": "sse-client", "version": "0.1"},
                    "capabilities": {},
                },
            }
            resp = await self._post_jsonrpc(payload, proto=proto, sid=None)
            txt = await resp.text()

            if resp.status != 200:
                if resp.status == 400 and ("protocol" in txt.lower() or "version" in txt.lower()):
                    continue
                raise RuntimeError(f"initialize HTTP {resp.status}: {txt}")

            data = self._parse_json_or_sse(txt)
            if "error" in data:
                raise RuntimeError(f"initialize error: {data['error']}")

            result = data.get("result", {})
            negotiated = result.get("protocolVersion", proto)
            sid = resp.headers.get("Mcp-Session-Id")
            return negotiated, sid

        raise RuntimeError("initialize: all protocol versions failed")

    async def _notify_initialized(self):
        assert self._session
        payload = {"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}}
        resp = await self._post_jsonrpc(payload, proto=self._protocol or self.PROTO_CANDIDATES[0], sid=self._session_id)
        _ = await resp.text()
        if resp.status not in (200, 202):
            raise RuntimeError(f"notifications/initialized HTTP {resp.status}: {_}")

    # ---------------- Request/Response ----------------

    async def _rpc(self, method: str, params: Dict[str, Any]) -> Any:
        assert self._session

        msg_id = self._next_id
        self._next_id += 1

        fut = asyncio.get_running_loop().create_future()
        self._pending[msg_id] = fut

        payload = {"jsonrpc": "2.0", "id": msg_id, "method": method, "params": params or {}}
        resp = await self._post_jsonrpc(payload, proto=self._protocol or self.PROTO_CANDIDATES[0], sid=self._session_id)

        # Some servers return response inline on POST; handle that too:
        txt = await resp.text()
        if resp.status != 200:
            self._pending.pop(msg_id, None)
            raise RuntimeError(f"{method} HTTP {resp.status}: {txt}")

        # If response body contains JSON, resolve immediately
        try:
            data = self._parse_json_or_sse(txt)
            if isinstance(data, dict) and data.get("id") == msg_id:
                self._pending.pop(msg_id, None)
                if "error" in data:
                    raise RuntimeError(f"{method} error: {data['error']}")
                return data.get("result")
        except Exception:
            pass

        # Otherwise wait for SSE to deliver it
        try:
            return await asyncio.wait_for(fut, timeout=self.timeout)
        finally:
            self._pending.pop(msg_id, None)

    # ---------------- SSE Loop ----------------

    async def _sse_reader_loop(self):
        """
        Reads Server-Sent Events. Looks for 'data: {json...}' lines.
        """
        assert self._session

        headers = {"Accept": "text/event-stream"}
        if self._session_id:
            headers["Mcp-Session-Id"] = self._session_id

        async with self._session.get(self.sse_url, headers=headers) as resp:
            if resp.status != 200:
                body = await resp.text()
                raise RuntimeError(f"SSE connect failed HTTP {resp.status}: {body}")

            async for raw_line in resp.content:
                if self._stop.is_set():
                    break

                line = raw_line.decode("utf-8", errors="ignore").strip()
                if not line.startswith("data:"):
                    continue

                data_str = line[len("data:"):].strip()
                if not data_str:
                    continue

                try:
                    msg = json.loads(data_str)
                except Exception:
                    continue

                if isinstance(msg, dict) and "id" in msg:
                    msg_id = msg.get("id")
                    fut = self._pending.get(msg_id)
                    if fut and not fut.done():
                        if "error" in msg:
                            fut.set_exception(RuntimeError(str(msg["error"])))
                        else:
                            fut.set_result(msg.get("result"))

    # ---------------- HTTP Helpers ----------------

    async def _post_jsonrpc(self, payload: Dict[str, Any], proto: str, sid: Optional[str]) -> aiohttp.ClientResponse:
        assert self._session
        headers = {
            "Accept": "application/json, text/event-stream",
            "Content-Type": "application/json",
            "MCP-Protocol-Version": proto,
        }
        if sid:
            headers["Mcp-Session-Id"] = sid
        return await self._session.post(self.base_url, json=payload, headers=headers)

    @staticmethod
    def _parse_json_or_sse(txt: str) -> dict:
        t = (txt or "").strip()
        if not t:
            return {}
        if t.startswith("{") or t.startswith("["):
            return json.loads(t)
        m = re.findall(r"^data:\s*(\{.*\})\s*$", t, flags=re.M)
        if m:
            return json.loads(m[-1])
        raise ValueError("Could not parse JSON")