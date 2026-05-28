# import asyncio
# import json
# import os
# from typing import Any, Dict, List, Optional


# class StdioMCPConnector:
#     """
#     MCP connector over STDIO:
#     - Launches server via subprocess (command + args)
#     - Sends JSON-RPC messages over stdin
#     - Receives JSON-RPC responses over stdout
#     """

#     def __init__(self, command: str, args: List[str], env: Optional[Dict[str, str]] = None, timeout: int = 60):
#         self.command = command
#         self.args = args
#         self.env = env or {}
#         self.timeout = timeout

#         self._proc: Optional[asyncio.subprocess.Process] = None
#         self._reader_task: Optional[asyncio.Task] = None

#         self._next_id = 1
#         self._pending: Dict[int, asyncio.Future] = {}

#         self.available_tools: List[Dict[str, Any]] = []

#         self.stdout_log_lines = []
#         self.stderr_text = ""

#     async def __aenter__(self):
#         merged_env = os.environ.copy()
#         merged_env.update(self.env)

#         self._proc = await asyncio.create_subprocess_exec(
#             self.command,
#             *self.args,
#             stdin=asyncio.subprocess.PIPE,
#             stdout=asyncio.subprocess.PIPE,
#             stderr=asyncio.subprocess.PIPE,
#             env=merged_env
#         )

#         # Background reader for stdout
#         self._reader_task = asyncio.create_task(self._reader_loop())

#         # MCP init
#         await self._initialize_flow()
#         return self

#     async def __aexit__(self, exc_type, exc, tb):
#         if self._reader_task:
#             self._reader_task.cancel()
#             try:
#                 await self._reader_task
#             except asyncio.CancelledError:
#                 pass
#             except Exception:
#                 pass

#         if self._proc:
#             try:
#                 if self._proc.stderr:
#                     try:
#                         stderr_bytes = await asyncio.wait_for(self._proc.stderr.read(), timeout=1)
#                         self.stderr_text = stderr_bytes.decode("utf-8", errors="ignore").strip()
#                     except Exception:
#                         pass

#                 self._proc.terminate()
#             except Exception:
#                 pass

#             try:
#                 await asyncio.wait_for(self._proc.wait(), timeout=3)
#             except Exception:
#                 try:
#                     self._proc.kill()
#                     await asyncio.wait_for(self._proc.wait(), timeout=2)
#                 except Exception:
#                     pass

#         self._proc = None

#     # ---------------- MCP Flow ----------------

#     async def _initialize_flow(self):
#         # initialize
#         await self._rpc("initialize", {
#             "protocolVersion": "2024-11-05",
#             "clientInfo": {"name": "stdio-client", "version": "0.1"},
#             "capabilities": {}
#         })

#         # notifications/initialized (notification)
#         await self._notify("notifications/initialized", {})

#         # load tools
#         await self.list_tools()

#     async def list_tools(self) -> List[Dict[str, Any]]:
#         res = await self._rpc("tools/list", {})
#         tools = res.get("tools", []) if isinstance(res, dict) else []
#         self.available_tools = tools
#         return tools

#     async def call_tool(self, name: str, arguments: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
#         res = await self._rpc("tools/call", {"name": name, "arguments": arguments or {}})
#         return res if isinstance(res, dict) else {}

#     # ---------------- JSON-RPC Helpers ----------------

#     async def _notify(self, method: str, params: Dict[str, Any]):
#         payload = {"jsonrpc": "2.0", "method": method, "params": params or {}}
#         await self._write(payload)

#     async def _rpc(self, method: str, params: Dict[str, Any]) -> Any:
#         msg_id = self._next_id
#         self._next_id += 1

#         loop = asyncio.get_running_loop()
#         fut = loop.create_future()
#         self._pending[msg_id] = fut

#         payload = {"jsonrpc": "2.0", "id": msg_id, "method": method, "params": params or {}}
#         await self._write(payload)

#         try:
#             return await asyncio.wait_for(fut, timeout=self.timeout)
#         finally:
#             self._pending.pop(msg_id, None)

#     async def _write(self, payload: Dict[str, Any]):
#         assert self._proc and self._proc.stdin, "STDIO process not started"

#         data = (json.dumps(payload) + "\n").encode("utf-8")
#         self._proc.stdin.write(data)
#         await self._proc.stdin.drain()

#     async def _reader_loop(self):
#         assert self._proc and self._proc.stdout, "STDIO process not started"

#         while True:
#             line = await self._proc.stdout.readline()
#             if not line:
#                 break

#             txt = line.decode("utf-8", errors="ignore").strip()
#             if not txt:
#                 continue

#             # Some servers print logs to stdout; ignore non-JSON
#             try:
#                 msg = json.loads(txt)
#             except Exception:
#                 self.stdout_log_lines.append(txt)
#                 continue

#             # JSON-RPC response
#             if isinstance(msg, dict) and "id" in msg:
#                 msg_id = msg.get("id")
#                 fut = self._pending.get(msg_id)
#                 if fut and not fut.done():
#                     if "error" in msg:
#                         error_payload = msg.get("error")
#                         fut.set_exception(RuntimeError(json.dumps(error_payload, ensure_ascii=False)))
#                     else:
#                         fut.set_result(msg.get("result"))




# import asyncio
# import json
# import os
# from typing import Any, Dict, List, Optional


# class StdioMCPConnector:
#     """
#     MCP connector over STDIO:
#     - Launches server via subprocess (command + args)
#     - Sends JSON-RPC messages over stdin
#     - Receives JSON-RPC responses over stdout
#     """

#     def __init__(self, command: str, args: List[str], env: Optional[Dict[str, str]] = None, timeout: int = 60):
#         self.command = command
#         self.args = args
#         self.env = env or {}
#         self.timeout = timeout

#         self._proc: Optional[asyncio.subprocess.Process] = None
#         self._reader_task: Optional[asyncio.Task] = None

#         self._next_id = 1
#         self._pending: Dict[int, asyncio.Future] = {}

#         self.available_tools: List[Dict[str, Any]] = []

#         self.stdout_log_lines = []
#         self.stderr_text = ""

#     async def __aenter__(self):
#         merged_env = os.environ.copy()
#         merged_env.update(self.env)

#         self._proc = await asyncio.create_subprocess_exec(
#             self.command,
#             *self.args,
#             stdin=asyncio.subprocess.PIPE,
#             stdout=asyncio.subprocess.PIPE,
#             stderr=asyncio.subprocess.PIPE,
#             env=merged_env
#         )

#         # Background reader for stdout
#         self._reader_task = asyncio.create_task(self._reader_loop())

#         # MCP init
#         await self._initialize_flow()
#         return self

#     async def __aexit__(self, exc_type, exc, tb):
#         if self._reader_task:
#             self._reader_task.cancel()
#             try:
#                 await self._reader_task
#             except asyncio.CancelledError:
#                 pass
#             except Exception:
#                 pass

#         if self._proc:
#             try:
#                 if self._proc.stderr:
#                     try:
#                         stderr_bytes = await asyncio.wait_for(self._proc.stderr.read(), timeout=1)
#                         self.stderr_text = stderr_bytes.decode("utf-8", errors="ignore").strip()
#                     except Exception:
#                         pass

#                 self._proc.terminate()
#             except Exception:
#                 pass

#             try:
#                 await asyncio.wait_for(self._proc.wait(), timeout=3)
#             except Exception:
#                 try:
#                     self._proc.kill()
#                     await asyncio.wait_for(self._proc.wait(), timeout=2)
#                 except Exception:
#                     pass

#         self._proc = None

#     # ---------------- MCP Flow ----------------

#     async def _initialize_flow(self):
#         # initialize
#         await self._rpc("initialize", {
#             "protocolVersion": "2024-11-05",
#             "clientInfo": {"name": "stdio-client", "version": "0.1"},
#             "capabilities": {}
#         })

#         # notifications/initialized (notification)
#         await self._notify("notifications/initialized", {})

#         # load tools
#         await self.list_tools()

#     async def list_tools(self) -> List[Dict[str, Any]]:
#         res = await self._rpc("tools/list", {})
#         tools = res.get("tools", []) if isinstance(res, dict) else []
#         self.available_tools = tools
#         return tools

#     async def call_tool(self, name: str, arguments: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
#         res = await self._rpc("tools/call", {"name": name, "arguments": arguments or {}})
#         return res if isinstance(res, dict) else {}

#     # ---------------- JSON-RPC Helpers ----------------

#     async def _notify(self, method: str, params: Dict[str, Any]):
#         payload = {"jsonrpc": "2.0", "method": method, "params": params or {}}
#         await self._write(payload)

#     async def _rpc(self, method: str, params: Dict[str, Any]) -> Any:
#         msg_id = self._next_id
#         self._next_id += 1

#         loop = asyncio.get_running_loop()
#         fut = loop.create_future()
#         self._pending[msg_id] = fut

#         payload = {"jsonrpc": "2.0", "id": msg_id, "method": method, "params": params or {}}
#         await self._write(payload)

#         try:
#             return await asyncio.wait_for(fut, timeout=self.timeout)
#         finally:
#             self._pending.pop(msg_id, None)

#     async def _write(self, payload: Dict[str, Any]):
#         assert self._proc and self._proc.stdin, "STDIO process not started"

#         data = (json.dumps(payload) + "\n").encode("utf-8")
#         self._proc.stdin.write(data)
#         await self._proc.stdin.drain()

#     async def _reader_loop(self):
#         assert self._proc and self._proc.stdout, "STDIO process not started"

#         while True:
#             line = await self._proc.stdout.readline()
#             if not line:
#                 break

#             txt = line.decode("utf-8", errors="ignore").strip()
#             if not txt:
#                 continue

#             # Some servers print logs to stdout; preserve non-JSON lines
#             try:
#                 msg = json.loads(txt)
#             except Exception:
#                 self.stdout_log_lines.append(txt)
#                 continue

#             # JSON-RPC response
#             if isinstance(msg, dict) and "id" in msg:
#                 msg_id = msg.get("id")
#                 fut = self._pending.get(msg_id)
#                 if fut and not fut.done():
#                     if "error" in msg:
#                         error_payload = msg.get("error")
#                         fut.set_exception(RuntimeError(json.dumps(error_payload, ensure_ascii=False)))
#                     else:
#                         fut.set_result(msg.get("result"))

#         for fut in self._pending.values():
#             if not fut.done():
#                 fut.set_exception(RuntimeError("STDIO process closed before response was received"))






import asyncio
import json
import os
from typing import Any, Dict, List, Optional


class StdioMCPConnector:
    def __init__(
        self,
        command: str,
        args: List[str],
        env: Optional[Dict[str, str]] = None,
        cwd: str = "",
        timeout: int = 60,
    ):
        self.command = command
        self.args = args
        self.env = env or {}
        self.cwd = cwd or None
        self.timeout = timeout

        self._proc: Optional[asyncio.subprocess.Process] = None
        self._reader_task: Optional[asyncio.Task] = None

        self._next_id = 1
        self._pending: Dict[int, asyncio.Future] = {}

        self.available_tools: List[Dict[str, Any]] = []
        self.stdout_log_lines: List[str] = []
        self.stderr_text = ""

    def _normalize_command_for_windows(self, command: str) -> str:
        if os.name == "nt" and command == "python3":
            return "python"
        return command

    async def __aenter__(self):
        command = self._normalize_command_for_windows(self.command)

        merged_env = os.environ.copy()
        merged_env.update(self.env)

        try:
            self._proc = await asyncio.create_subprocess_exec(
                command,
                *self.args,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=merged_env,
                cwd=self.cwd,
            )
        except FileNotFoundError as e:
            raise RuntimeError(
                f"Failed to start stdio server: {e}. "
                f"command={command} args={self.args} cwd={self.cwd}"
            )

        self._reader_task = asyncio.create_task(self._reader_loop())
        await self._initialize_flow()
        return self

    async def __aexit__(self, exc_type, exc, tb):
        if self._reader_task:
            self._reader_task.cancel()
            try:
                await self._reader_task
            except Exception:
                pass

        if self._proc:
            try:
                if self._proc.stderr:
                    try:
                        stderr_bytes = await asyncio.wait_for(self._proc.stderr.read(), timeout=1)
                        self.stderr_text = stderr_bytes.decode("utf-8", errors="ignore").strip()
                    except Exception:
                        pass

                self._proc.terminate()
            except Exception:
                pass

            try:
                await asyncio.wait_for(self._proc.wait(), timeout=3)
            except Exception:
                try:
                    self._proc.kill()
                    await asyncio.wait_for(self._proc.wait(), timeout=2)
                except Exception:
                    pass

        self._proc = None

    async def _initialize_flow(self):
        await self._rpc(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "clientInfo": {"name": "stdio-client", "version": "0.1"},
                "capabilities": {},
            },
        )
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
        payload = {"jsonrpc": "2.0", "method": method, "params": params or {}}
        await self._write(payload)

    async def _rpc(self, method: str, params: Dict[str, Any]) -> Any:
        msg_id = self._next_id
        self._next_id += 1

        loop = asyncio.get_running_loop()
        fut = loop.create_future()
        self._pending[msg_id] = fut

        payload = {"jsonrpc": "2.0", "id": msg_id, "method": method, "params": params or {}}
        await self._write(payload)

        try:
            return await asyncio.wait_for(fut, timeout=self.timeout)
        except asyncio.TimeoutError:
            extra = f" stderr={self.stderr_text}" if self.stderr_text else ""
            raise RuntimeError(f"STDIO timeout waiting for {method}.{extra}")
        finally:
            self._pending.pop(msg_id, None)

    async def _write(self, payload: Dict[str, Any]):
        assert self._proc and self._proc.stdin, "STDIO process not started"

        if self._proc.returncode is not None:
            extra = f" stderr={self.stderr_text}" if self.stderr_text else ""
            raise RuntimeError(f"STDIO process closed before request was sent.{extra}")

        data = (json.dumps(payload) + "\n").encode("utf-8")
        self._proc.stdin.write(data)
        await self._proc.stdin.drain()

    async def _reader_loop(self):
        assert self._proc and self._proc.stdout, "STDIO process not started"

        while True:
            line = await self._proc.stdout.readline()
            if not line:
                break

            txt = line.decode("utf-8", errors="ignore").strip()
            if not txt:
                continue

            try:
                msg = json.loads(txt)
            except Exception:
                self.stdout_log_lines.append(txt)
                continue

            if isinstance(msg, dict) and "id" in msg:
                msg_id = msg.get("id")
                fut = self._pending.get(msg_id)
                if fut and not fut.done():
                    if "error" in msg:
                        fut.set_exception(RuntimeError(json.dumps(msg.get("error"), ensure_ascii=False)))
                    else:
                        fut.set_result(msg.get("result"))

        if self._proc and self._proc.stderr:
            try:
                stderr_bytes = await asyncio.wait_for(self._proc.stderr.read(), timeout=1)
                self.stderr_text = stderr_bytes.decode("utf-8", errors="ignore").strip()
            except Exception:
                pass

        for fut in self._pending.values():
            if not fut.done():
                extra = f" stderr={self.stderr_text}" if self.stderr_text else ""
                fut.set_exception(RuntimeError(f"STDIO process closed before response was received.{extra}"))