from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, Mapping


class ContainerPolicyError(ValueError):
    pass


@dataclass(frozen=True)
class ContainerPolicy:
    """Minimum OCI isolation profile; the injected runner must enforce every field."""
    image: str
    memory_limit: str = "1g"
    cpu_limit: str = "1.0"
    pids_limit: int = 128
    timeout_seconds: int = 120
    max_output_bytes: int = 1_000_000

    def validate(self) -> None:
        if "@sha256:" not in self.image:
            raise ContainerPolicyError("Container image must be pinned by sha256 digest")
        if self.pids_limit < 1 or self.timeout_seconds < 1 or self.max_output_bytes < 1:
            raise ContainerPolicyError("Container resource limits must be positive")


class ContainerAgentExecutor:
    """Delegates execution to a host-managed Docker/Podman/Kubernetes runner.

    The runner is responsible for actually enforcing the supplied OCI controls:
    no network, read-only root filesystem, non-root UID, all capabilities dropped,
    no-new-privileges, resource limits, bounded output, and a read-only workspace
    unless a narrowly scoped writable mount is explicitly required.
    """

    REQUIRED_POLICY = {
        "network_mode": "none",
        "read_only_rootfs": True,
        "user": "65532:65532",
        "cap_drop": ["ALL"],
        "no_new_privileges": True,
        "privileged": False,
    }

    def __init__(self, policy: ContainerPolicy, runner: Callable[[Dict[str, Any], Dict[str, Any]], Dict[str, Any]]):
        policy.validate()
        self.policy = policy
        self.runner = runner

    def __call__(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        spec = {
            "image": self.policy.image,
            "network_mode": "none",
            "read_only_rootfs": True,
            "user": "65532:65532",
            "cap_drop": ["ALL"],
            "no_new_privileges": True,
            "privileged": False,
            "memory_limit": self.policy.memory_limit,
            "cpu_limit": self.policy.cpu_limit,
            "pids_limit": self.policy.pids_limit,
            "timeout_seconds": self.policy.timeout_seconds,
            "max_output_bytes": self.policy.max_output_bytes,
        }
        result = self.runner(spec, payload)
        if not isinstance(result, dict):
            raise TypeError("Container runner must return a JSON-compatible dict")
        return result
