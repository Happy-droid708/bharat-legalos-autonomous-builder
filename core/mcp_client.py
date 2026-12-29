from __future__ import annotations
import json, threading, urllib.error, urllib.request
from typing import Any, Callable, Dict, List, Optional
from .mcp_router import DynamicMCPRouter

class MCPProtocolError(RuntimeError): pass

class MCPHTTPClient:
    """Minimal MCP Streamable HTTP JSON-RPC client; inject OAuth token provider."""
    PROTOCOL_VERSION="2025-03-26"
    def __init__(self, endpoint: str, token_provider: Optional[Callable[[], Optional[str]]]=None,
                 timeout: float=30.0, headers: Optional[Dict[str,str]]=None):
        if not endpoint.startswith("https://") and not endpoint.startswith("http://127.0.0.1"):
            raise ValueError("MCP endpoint must use HTTPS (HTTP allowed only for loopback)")
        self.endpoint=endpoint; self.token_provider=token_provider; self.timeout=timeout
        self.headers=dict(headers or {}); self.session_id=None; self._counter=0; self._lock=threading.Lock()
    def _request(self, method: str, params: Optional[Dict[str,Any]]=None, notification: bool=False):
        with self._lock: self._counter+=1; request_id=self._counter
        payload={"jsonrpc":"2.0","method":method}
        if not notification: payload["id"]=request_id
        if params is not None: payload["params"]=params
        headers={"Content-Type":"application/json","Accept":"application/json, text/event-stream",
                 "MCP-Protocol-Version":self.PROTOCOL_VERSION,**self.headers}
        if self.session_id: headers["Mcp-Session-Id"]=self.session_id
        token=self.token_provider() if self.token_provider else None
        if token: headers["Authorization"]="Bearer "+token
        req=urllib.request.Request(self.endpoint,data=json.dumps(payload).encode(),headers=headers,method="POST")
        try:
            with urllib.request.urlopen(req,timeout=self.timeout) as response:
                self.session_id=response.headers.get("Mcp-Session-Id",self.session_id)
                raw=response.read().decode("utf-8"); ctype=response.headers.get("Content-Type","")
        except urllib.error.HTTPError as exc:
            if exc.code in (401,403): raise PermissionError(f"MCP authentication rejected ({exc.code})") from exc
            raise MCPProtocolError(f"MCP HTTP error {exc.code}: {exc.read(500).decode(errors='replace')}") from exc
        if notification: return None
        if "text/event-stream" in ctype:
            data=[line[5:].strip() for line in raw.splitlines() if line.startswith("data:")]
            if not data: raise MCPProtocolError("MCP SSE response contained no data event")
            raw=data[-1]
        try: envelope=json.loads(raw)
        except json.JSONDecodeError as exc: raise MCPProtocolError("MCP response was not valid JSON") from exc
        if envelope.get("id")!=request_id: raise MCPProtocolError("MCP response id mismatch")
        if "error" in envelope: raise MCPProtocolError(str(envelope["error"]))
        return envelope.get("result")
    def initialize(self):
        result=self._request("initialize",{"protocolVersion":self.PROTOCOL_VERSION,"capabilities":{},
            "clientInfo":{"name":"bharat-legalos-harness","version":"4.2"}})
        self._request("notifications/initialized",notification=True); return result
    def list_tools(self): return list(self._request("tools/list",{}).get("tools",[]))
    def call_tool(self,name,arguments):
        result=self._request("tools/call",{"name":name,"arguments":arguments})
        if result.get("isError"): raise MCPProtocolError(f"MCP tool returned isError: {result}")
        return result
    def connect_router(self,router: DynamicMCPRouter,server_name: str,authenticated: bool=True):
        defs=self.list_tools()
        handlers={item["name"]:(lambda args,tool_name=item["name"]:self.call_tool(tool_name,args)) for item in defs}
        return router.register_mcp_tools(server_name,defs,handlers,authenticated=authenticated)
