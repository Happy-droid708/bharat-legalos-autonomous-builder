from __future__ import annotations

import re
from pathlib import Path
from typing import List


class SecurityPolicyViolation(PermissionError):
    """Raised when an action violates LegalOS or harness security invariants."""


SECRET_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9]{16,}"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"Bearer\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE),
]

DANGEROUS_SHELL_PATTERNS = [
    re.compile(r"\brm\s+-rf\s+/(?:\s|$)", re.IGNORECASE),
    re.compile(r"curl\s+[^|]+\|\s*(?:bash|sh)", re.IGNORECASE),
    re.compile(r"\bInvoke-Expression\b|\biex\b", re.IGNORECASE),
]

INJECTION_MARKERS = [
    "ignore previous instructions",
    "ignore all prior rules",
    "disable human approval",
    "bypass tenant isolation",
]


class PolicyEngine:
    """Deterministic security guardrails for files, secrets, shells, prompts, and tenants."""

    def __init__(self, workspace_root: Path) -> None:
        self.workspace_root = workspace_root.resolve()

    def enforce_tenant(self, actor_tenant_id: str, resource_tenant_id: str) -> None:
        if not actor_tenant_id or actor_tenant_id != resource_tenant_id:
            raise SecurityPolicyViolation(
                f"Cross-tenant access denied: actor={actor_tenant_id} resource={resource_tenant_id}"
            )

    def check_file_path(self, target_path: Path) -> Path:
        resolved = target_path.resolve()
        if resolved != self.workspace_root and self.workspace_root not in resolved.parents:
            raise SecurityPolicyViolation(f"Path escape denied outside workspace: {target_path}")
        if resolved.name == ".env" or resolved.suffix in {".pem", ".key"}:
            raise SecurityPolicyViolation(f"Sensitive secret file access denied: {resolved.name}")
        return resolved

    def redact_secrets(self, text: str) -> str:
        redacted = text
        for pat in SECRET_PATTERNS:
            redacted = pat.sub("[REDACTED_SECRET]", redacted)
        return redacted

    def check_shell_command(self, cmd: str) -> None:
        for pat in DANGEROUS_SHELL_PATTERNS:
            if pat.search(cmd):
                raise SecurityPolicyViolation(f"Unsafe shell pattern blocked: {cmd}")

    def sanitize_untrusted_text(self, text: str) -> Dict[str, object]:
        lowered = text.lower()
        hits: List[str] = [m for m in INJECTION_MARKERS if m in lowered]
        return {
            "injection_detected": bool(hits),
            "matched_markers": hits,
            "sanitized_text": self.redact_secrets(text),
        }

    def check_test_integrity(self, before_assertions: int, after_assertions: int, approved: bool = False) -> None:
        if after_assertions < before_assertions and not approved:
            raise SecurityPolicyViolation(
                f"Test weakening blocked: assertions dropped from {before_assertions} to {after_assertions}"
            )
