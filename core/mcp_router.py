from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


class ToolAuthError(PermissionError):
    """Raised when the host has not authenticated the requested tool."""


class ToolSchemaError(ValueError):
    """Raised when tool parameters do not match the declared input schema."""


class ToolTimeoutError(TimeoutError):
    """A timed-out invocation has an unknown outcome; it must not be auto-retried."""


@dataclass
class ToolSpec:
    name: str
    required_params: List[str] = field(default_factory=list)
    input_schema: Dict[str, Any] = field(default_factory=dict)
    auth_required: bool = False
    authenticated: bool = True
    fallback_tool: Optional[str] = None
    read_only: bool = False
    idempotent: bool = False
    timeout_seconds: float = 30.0
    handler: Optional[Callable[[Dict[str, Any]], Any]] = None


def _matches_type(value: Any, expected: str) -> bool:
    checks = {
        "object": lambda v: isinstance(v, dict),
        "array": lambda v: isinstance(v, list),
        "string": lambda v: isinstance(v, str),
        "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
        "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
        "boolean": lambda v: isinstance(v, bool),
        "null": lambda v: v is None,
    }
    return expected not in checks or checks[expected](value)


def _validate_schema(params: Dict[str, Any], schema: Dict[str, Any], path: str = "$") -> None:
    """Fail-closed validator for common JSON Schema 2020-12 keywords.

    External $ref and composition keywords are deliberately rejected; no network
    dereferencing or permissive partial interpretation is attempted.
    """
    unsupported = {"$ref", "oneOf", "anyOf", "allOf", "not", "if", "then", "else"}
    present = unsupported.intersection(schema)
    if present:
        raise ToolSchemaError(f"Unsupported schema keywords at {path}: {sorted(present)}")
    expected = schema.get("type")
    if isinstance(expected, str) and not _matches_type(params, expected):
        raise ToolSchemaError(f"{path} must be {expected}")
    if "enum" in schema and params not in schema["enum"]:
        raise ToolSchemaError(f"{path} must match one of the declared enum values")
    if isinstance(params, dict):
        missing = [key for key in schema.get("required", []) if key not in params]
        if missing:
            raise ToolSchemaError(f"{path} missing required properties: {missing}")
        properties = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            extra = set(params) - set(properties)
            if extra:
                raise ToolSchemaError(f"{path} contains undeclared properties: {sorted(extra)}")
        for key, value in params.items():
            if key in properties:
                _validate_schema(value, properties[key], f"{path}.{key}")
    if isinstance(params, list) and isinstance(schema.get("items"), dict):
        for index, value in enumerate(params):
            _validate_schema(value, schema["items"], f"{path}[{index}]")
    if isinstance(params, str):
        if "minLength" in schema and len(params) < schema["minLength"]:
            raise ToolSchemaError(f"{path} is shorter than minLength")
        if "maxLength" in schema and len(params) > schema["maxLength"]:
            raise ToolSchemaError(f"{path} exceeds maxLength")
    if isinstance(params, (int, float)) and not isinstance(params, bool):
        if "minimum" in schema and params < schema["minimum"]:
            raise ToolSchemaError(f"{path} is below minimum")
        if "maximum" in schema and params > schema["maximum"]:
            raise ToolSchemaError(f"{path} exceeds maximum")


class DynamicMCPRouter:
    """Registers MCP tools/list results and routes validated calls to host-bound handlers.

    Transport, OAuth discovery, token acquisition and JSON-RPC are host responsibilities;
    this class is a policy/validation router, not a complete MCP client implementation.
    """

    def __init__(self, max_retries: int = 1) -> None:
        self.max_retries = max(0, max_retries)
        self.tools: Dict[str, ToolSpec] = {}

    def register(self, spec: ToolSpec) -> None:
        if not spec.name or spec.name in self.tools:
            raise ValueError(f"Tool name must be non-empty and unique: {spec.name!r}")
        if spec.input_schema and spec.input_schema.get("type") != "object":
            raise ToolSchemaError("MCP tool inputSchema root must have type='object'")
        self.tools[spec.name] = spec

    def register_mcp_tools(
        self, server_name: str, tools: List[Dict[str, Any]],
        handlers: Dict[str, Callable[[Dict[str, Any]], Any]],
        authenticated: bool = True,
    ) -> List[str]:
        """Import a tools/list result; names are server-qualified to prevent collisions."""
        registered: List[str] = []
        for item in tools:
            name = item.get("name")
            schema = item.get("inputSchema")
            if not isinstance(name, str) or not isinstance(schema, dict):
                raise ToolSchemaError("MCP tool requires name and object inputSchema")
            qualified = f"{server_name}.{name}"
            self.register(ToolSpec(
                name=qualified, input_schema=schema,
                required_params=list(schema.get("required", [])),
                auth_required=True, authenticated=authenticated,
                handler=handlers.get(name),
                read_only=bool(item.get("annotations", {}).get("readOnlyHint", False)),
                idempotent=bool(item.get("annotations", {}).get("idempotentHint", False)),
            ))
            registered.append(qualified)
        return registered

    def validate_call(self, tool_name: str, params: Dict[str, Any]) -> ToolSpec:
        if tool_name not in self.tools:
            raise KeyError(f"Unknown tool: {tool_name}")
        spec = self.tools[tool_name]
        if spec.auth_required and not spec.authenticated:
            raise ToolAuthError(f"Tool '{tool_name}' requires authentication; no fallback is attempted")
        if not isinstance(params, dict):
            raise ToolSchemaError("Tool arguments must be an object")
        if spec.input_schema:
            _validate_schema(params, spec.input_schema)
        else:
            missing = [p for p in spec.required_params if p not in params or params[p] is None]
            if missing:
                raise ToolSchemaError(f"Tool '{tool_name}' missing required parameters: {missing}")
        return spec

    def invoke(self, tool_name: str, params: Dict[str, Any]) -> Dict[str, Any]:
        spec = self.validate_call(tool_name, params)
        if not spec.handler:
            raise RuntimeError(f"No handler bound for tool '{tool_name}'")
        attempts = self.max_retries + 1 if spec.idempotent and spec.read_only else 1
        last_error: Optional[Exception] = None
        for attempt in range(1, attempts + 1):
            executor = ThreadPoolExecutor(max_workers=1)
            future = executor.submit(spec.handler, params)
            try:
                output = future.result(timeout=spec.timeout_seconds)
                executor.shutdown(wait=True)
                return {"tool": tool_name, "attempt": attempt, "ok": True, "output": output}
            except FutureTimeout as exc:
                future.cancel()
                executor.shutdown(wait=False, cancel_futures=True)
                raise ToolTimeoutError(
                    f"Tool '{tool_name}' timed out; outcome may be unknown. Do not replay automatically."
                ) from exc
            except (ConnectionError, OSError) as exc:
                executor.shutdown(wait=False, cancel_futures=True)
                last_error = exc
                if attempt >= attempts:
                    break
            except Exception:
                executor.shutdown(wait=False, cancel_futures=True)
                raise

        if spec.fallback_tool:
            fallback = self.tools.get(spec.fallback_tool)
            if fallback and spec.read_only and fallback.read_only:
                # Revalidate against the fallback's own schema; never reuse blindly.
                self.validate_call(fallback.name, params)
                result = self.invoke(fallback.name, params)
                result["fallback_from"] = tool_name
                result["fallback_reason"] = str(last_error)
                return result
        raise RuntimeError(f"Tool '{tool_name}' failed after {attempts} safe attempt(s): {last_error}")
