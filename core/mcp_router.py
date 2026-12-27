from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


class ToolAuthError(PermissionError):
    """Raised when a tool requires authentication that is not currently active."""


class ToolSchemaError(ValueError):
    """Raised when tool parameters fail schema validation."""


@dataclass
class ToolSpec:
    name: str
    required_params: List[str] = field(default_factory=list)
    auth_required: bool = False
    authenticated: bool = True
    fallback_tool: Optional[str] = None
    handler: Optional[Callable[[Dict[str, Any]], Any]] = None


class DynamicMCPRouter:
    """Validates schemas, checks auth, retries transient failures, and routes to safe fallbacks."""

    def __init__(self, max_retries: int = 2) -> None:
        self.max_retries = max_retries
        self.tools: Dict[str, ToolSpec] = {}

    def register(self, spec: ToolSpec) -> None:
        self.tools[spec.name] = spec

    def validate_call(self, tool_name: str, params: Dict[str, Any]) -> ToolSpec:
        if tool_name not in self.tools:
            raise KeyError(f"Unknown tool: {tool_name}")
        spec = self.tools[tool_name]
        if spec.auth_required and not spec.authenticated:
            raise ToolAuthError(f"Tool '{tool_name}' requires authentication before execution")
        missing = [p for p in spec.required_params if p not in params or params[p] is None]
        if missing:
            raise ToolSchemaError(f"Tool '{tool_name}' missing required parameters: {missing}")
        return spec

    def invoke(self, tool_name: str, params: Dict[str, Any]) -> Dict[str, Any]:
        try:
            spec = self.validate_call(tool_name, params)
        except ToolAuthError as exc:
            spec = self.tools.get(tool_name)
            if spec and spec.fallback_tool and spec.fallback_tool in self.tools:
                res = self.invoke(spec.fallback_tool, params)
                res["fallback_from"] = tool_name
                res["fallback_reason"] = str(exc)
                return res
            raise

        last_err: Optional[Exception] = None
        for attempt in range(1, self.max_retries + 2):
            try:
                if not spec.handler:
                    raise RuntimeError(f"No handler bound for tool '{tool_name}'")
                output = spec.handler(params)
                return {"tool": tool_name, "attempt": attempt, "ok": True, "output": output}
            except Exception as exc:
                last_err = exc

        if spec.fallback_tool and spec.fallback_tool in self.tools:
            res = self.invoke(spec.fallback_tool, params)
            res["fallback_from"] = tool_name
            res["fallback_reason"] = str(last_err)
            return res
        raise RuntimeError(f"Tool '{tool_name}' failed after {self.max_retries + 1} attempts: {last_err}")
