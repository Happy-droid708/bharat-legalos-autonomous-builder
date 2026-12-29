from __future__ import annotations

import asyncio
import threading
from typing import Any, Callable, Dict, Optional

from .mcp_router import DynamicMCPRouter


class MCPSDKAdapterError(RuntimeError):
    pass


def _plain(value: Any) -> Any:
    if hasattr(value, "model_dump"):
        return value.model_dump(by_alias=True, exclude_none=True)
    if hasattr(value, "dict"):
        return value.dict(by_alias=True, exclude_none=True)
    if isinstance(value, list):
        return [_plain(item) for item in value]
    if isinstance(value, dict):
        return {key: _plain(item) for key, item in value.items()}
    return value


class MCPSDKAdapter:
    """Bridge an official MCP Python SDK client to the synchronous policy router.

    client_factory(endpoint, token_provider) must return an async context manager
    whose client implements async list_tools() and call_tool(name, arguments).
    A dedicated event-loop thread keeps the SDK session alive while synchronous
    router handlers invoke tools. OAuth and token lifecycle remain host-owned.
    """

    def __init__(self, endpoint: str, client_factory: Callable[..., Any],
                 token_provider: Optional[Callable[[], Optional[str]]] = None,
                 call_timeout_seconds: float = 60.0):
        if not endpoint.startswith("https://") and not endpoint.startswith("http://127.0.0.1"):
            raise ValueError("MCP endpoint must use HTTPS (HTTP allowed only for loopback)")
        if call_timeout_seconds <= 0:
            raise ValueError("call_timeout_seconds must be positive")
        self.endpoint = endpoint
        self.client_factory = client_factory
        self.token_provider = token_provider
        self.call_timeout_seconds = call_timeout_seconds
        self._loop = None
        self._thread = None
        self._context = None
        self._client = None
        self._lock = threading.Lock()

    def _ensure_loop(self) -> None:
        if self._loop is not None:
            return
        ready = threading.Event()
        def run_loop():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            self._loop = loop
            ready.set()
            loop.run_forever()
            pending = asyncio.all_tasks(loop)
            for task in pending:
                task.cancel()
            if pending:
                loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
            loop.close()
        self._thread = threading.Thread(target=run_loop, name="legalos-mcp-sdk", daemon=True)
        self._thread.start()
        ready.wait()

    def _submit(self, coroutine):
        self._ensure_loop()
        return asyncio.run_coroutine_threadsafe(coroutine, self._loop).result(
            timeout=self.call_timeout_seconds
        )

    async def _connect(self, router: DynamicMCPRouter, server_name: str,
                       authenticated: bool) -> list[str]:
        self._context = self.client_factory(self.endpoint, self.token_provider)
        self._client = await self._context.__aenter__()
        try:
            listed = _plain(await self._client.list_tools())
            definitions = listed.get("tools", []) if isinstance(listed, dict) else listed
            if not isinstance(definitions, list):
                raise MCPSDKAdapterError("MCP SDK list_tools returned an invalid result")
            handlers = {}
            for definition in definitions:
                name = definition.get("name")
                if not name:
                    raise MCPSDKAdapterError("MCP tool definition has no name")
                handlers[name] = lambda args, tool_name=name: self._call_tool_sync(tool_name, args)
            return router.register_mcp_tools(server_name, definitions, handlers,
                                              authenticated=authenticated)
        except Exception:
            await self._context.__aexit__(None, None, None)
            self._context = None
            self._client = None
            raise

    async def _call_tool(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        result = _plain(await self._client.call_tool(name, arguments))
        if isinstance(result, dict):
            return result
        raise MCPSDKAdapterError("MCP SDK call_tool returned an unsupported result")

    def _call_tool_sync(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        if self._loop is None:
            raise MCPSDKAdapterError("MCP SDK adapter is not connected")
        return asyncio.run_coroutine_threadsafe(
            self._call_tool(name, arguments), self._loop
        ).result(timeout=self.call_timeout_seconds)

    def connect_router(self, router: DynamicMCPRouter, server_name: str,
                       authenticated: bool = True) -> list[str]:
        with self._lock:
            if self._client is not None:
                raise MCPSDKAdapterError("Adapter is already connected; close it before reconnecting")
            return self._submit(self._connect(router, server_name, authenticated))

    async def _close(self) -> None:
        if self._context is not None:
            await self._context.__aexit__(None, None, None)
        self._context = None
        self._client = None

    def close(self) -> None:
        if self._loop is None:
            return
        try:
            self._submit(self._close())
        finally:
            self._loop.call_soon_threadsafe(self._loop.stop)
            self._thread.join(timeout=5)
            self._loop = None
            self._thread = None
