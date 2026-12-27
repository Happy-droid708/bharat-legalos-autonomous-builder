from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

SKILL_ROOT = Path(__file__).resolve().parents[1]
SPEC_PATH = SKILL_ROOT / "system-design" / "task-state-machine.json"

# This is an authorization allowlist, not a claim that the harness can independently
# establish professional credentials. The host must populate ActorContext from a
# trusted, authenticated identity provider.
AUTHORIZED_HUMAN_APPROVER_ROLES = {
    "ADVOCATE", "CA", "CS", "CMA", "AUTHORIZED_SIGNATORY",
}


class InvalidTransitionError(ValueError):
    """Raised when a task state transition violates the formal state machine."""


class VerificationSeparationError(PermissionError):
    """Raised when the implementing agent attempts to self-verify a task."""


class HumanApprovalRequiredError(PermissionError):
    """Raised when an actor is not an authorized human approver."""


@dataclass
class ActorContext:
    actor_id: str
    role: str
    is_human: bool = False


@dataclass
class TaskRecord:
    task_id: str
    title: str
    priority: str = "P1"
    deps: List[str] = field(default_factory=list)
    state: str = "DISCOVERED"
    assigned_agent: Optional[str] = None
    implementer_id: Optional[str] = None
    reviewer_id: Optional[str] = None
    retries: int = 0
    max_retries: int = 3
    requires_human_approval: bool = False
    human_approved_by: Optional[str] = None
    evidence: Dict[str, Any] = field(default_factory=dict)
    history: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id, "title": self.title, "priority": self.priority,
            "deps": list(self.deps), "state": self.state, "assigned_agent": self.assigned_agent,
            "implementer_id": self.implementer_id, "reviewer_id": self.reviewer_id,
            "retries": self.retries, "max_retries": self.max_retries,
            "requires_human_approval": self.requires_human_approval,
            "human_approved_by": self.human_approved_by, "evidence": dict(self.evidence),
            "history": list(self.history),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TaskRecord":
        return cls(
            task_id=data["task_id"], title=data["title"], priority=data.get("priority", "P1"),
            deps=list(data.get("deps", [])), state=data.get("state", "DISCOVERED"),
            assigned_agent=data.get("assigned_agent"), implementer_id=data.get("implementer_id"),
            reviewer_id=data.get("reviewer_id"), retries=int(data.get("retries", 0)),
            max_retries=int(data.get("max_retries", 3)),
            requires_human_approval=bool(data.get("requires_human_approval", False)),
            human_approved_by=data.get("human_approved_by"), evidence=dict(data.get("evidence", {})),
            history=list(data.get("history", [])),
        )


class TaskStateMachine:
    """Enforces lifecycle transitions, licensed-role approval, and independent review."""

    def __init__(self, spec_path: Path = SPEC_PATH) -> None:
        self.spec = json.loads(spec_path.read_text(encoding="utf-8"))
        self.states: Dict[str, Dict[str, Any]] = self.spec["states"]
        self.transitions: Dict[str, Set[str]] = {k: set(v) for k, v in self.spec["transitions"].items()}

    def transition(
        self, task: TaskRecord, target_state: str, actor: ActorContext,
        evidence_updates: Optional[Dict[str, Any]] = None, reason: str = "",
    ) -> TaskRecord:
        if target_state not in self.states:
            raise InvalidTransitionError(f"Unknown state: {target_state}")
        if target_state not in self.transitions.get(task.state, set()):
            raise InvalidTransitionError(f"Invalid transition for {task.task_id}: {task.state} -> {target_state}")

        if task.state == "NEEDS_HUMAN_APPROVAL" and target_state != "CANCELLED":
            role = actor.role.strip().upper()
            if not actor.is_human or role not in AUTHORIZED_HUMAN_APPROVER_ROLES:
                raise HumanApprovalRequiredError(
                    f"Approval requires an authenticated human in one of: {sorted(AUTHORIZED_HUMAN_APPROVER_ROLES)}"
                )
            if target_state != "READY":
                raise HumanApprovalRequiredError("Human approval may only resume a gated task to READY")
            task.human_approved_by = actor.actor_id
            task.evidence["human_approval"] = {
                "actor_id": actor.actor_id, "role": role,
                "approved_at": datetime.now(timezone.utc).isoformat(), "reason": reason,
            }

        if evidence_updates:
            task.evidence.update(evidence_updates)

        if target_state == "VERIFIED":
            if not task.implementer_id:
                raise VerificationSeparationError(f"Cannot verify {task.task_id}: implementer_id is missing")
            if actor.actor_id == task.implementer_id:
                raise VerificationSeparationError(f"Self-verification forbidden for {task.task_id}")
            if actor.role.strip().upper() not in {"INDEPENDENT_REVIEWER", "QA_REVIEWER", "SECURITY_REVIEWER"}:
                raise VerificationSeparationError("VERIFIED requires an explicitly designated reviewer role")
            test_res = task.evidence.get("test_results")
            if not isinstance(test_res, dict) or test_res.get("all_passed") is not True:
                raise InvalidTransitionError(f"Cannot verify {task.task_id}: passing test_results required")
            review = task.evidence.get("review_result")
            if not isinstance(review, dict) or review.get("approved") is not True:
                raise InvalidTransitionError(f"Cannot verify {task.task_id}: independent review evidence required")
            task.reviewer_id = actor.actor_id
            task.evidence["independent_review_pass"] = True

        if target_state == "COMPLETED":
            if not task.reviewer_id or actor.actor_id != task.reviewer_id:
                raise VerificationSeparationError("Only the independent reviewer may close a verified task")

        for key in self.states[target_state].get("requires_evidence", []):
            if not task.evidence.get(key):
                raise InvalidTransitionError(f"Missing required evidence '{key}' for {task.task_id} -> {target_state}")

        if target_state == "RETRY_PENDING":
            task.retries += 1
            if task.retries > task.max_retries:
                target_state = "FAILED"
                task.evidence["failure_reason"] = f"Retry budget exhausted ({task.retries - 1}/{task.max_retries})"

        previous = task.state
        task.state = target_state
        task.history.append({
            "timestamp": datetime.now(timezone.utc).isoformat(), "from": previous,
            "to": target_state, "actor_id": actor.actor_id, "role": actor.role, "reason": reason,
        })
        return task
