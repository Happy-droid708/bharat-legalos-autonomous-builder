from __future__ import annotations

import asyncio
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
    """Bridge an official MCP Python SDK Client to the existing schema-aware router.

    client_factory(endpoint, token_provider) must return an async context manager
    whose client implements async list_tools() and call_tool(name, arguments).
    This factory boundary keeps OAuth/token lifecycle in the host application.
    """

    def __init__(self, endpoint: str, client_factory: Callable[..., Any],
                 token_provider: Optional[Callable[[], Optional[str]]] = None):
        if not endpoint.startswith("https://") and not endpoint.startswith("http://127.0.0.1"):
            raise ValueError("MCP endpoint must use HTTPS (HTTP allowed only for loopback)")
        self.endpoint = endpoint
        self.client_factory = client_factory
        self.token_provider = token_provider

    def _run(self, awaitable):
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(awaitable)
        raise MCPSDKAdapterError("Synchronous adapter cannot run inside an active event loop; call async methods")

    async def connect_router_async(self, router: DynamicMCPRouter, server_name: str,
                                   authenticated: bool = True) -> list[str]:
        async with self.client_factory(self.endpoint, self.token_provider) as client:
            listed = _plain(await client.list_tools())
            definitions = listed.get("tools", []) if isinstance(listed, dict) else listed
            if not isinstance(definitions, list):
                raise MCPSDKAdapterError("MCP SDK list_tools returned an invalid result")
            # Keep the SDK session alive for the lifetime of registered handlers.
            handlers = {}
            for definition in definitions:
                name = definition.get("name")
                if not name:
                    raise MCPSDKAdapterError("MCP tool definition has no name")
                handlers[name] = (lambda args, tool_name=name: self._call_tool(client, tool_name, args))
            return router.register_mcp_tools(server_name, definitions, handlers, authenticated=authenticated)

    async def _call_tool(self, client: Any, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        result = _plain(await client.call_tool(name, arguments))
        if isinstance(result, dict):
            return result
        raise MCPSDKAdapterError("MCP SDK call_tool returned an unsupported result")

    def connect_router(self, router: DynamicMCPRouter, server_name: str,
                       authenticated: bool = True) -> list[str]:
        return self._run(self.connect_router_async(router, server_name, authenticated))
