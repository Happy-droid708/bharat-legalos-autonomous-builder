from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from .state_machine import TaskRecord


class AmbiguousOperationError(RuntimeError):
    """An operation started but has no durable completion record; replay is unsafe."""


class PersistentStateManager:
    """Atomic run-state store with a write-ahead operation journal.

    JSON replacement is atomic on a single filesystem. This is not a multi-process
    database/lock; use one orchestrator writer per run or move to SQLite for concurrency.
    """

    def __init__(self, state_file: Path) -> None:
        self.state_file = state_file
        self.state_file.parent.mkdir(parents=True, exist_ok=True)

    def init_run(self, run_id: str, objective: str, tasks: List[TaskRecord]) -> Dict[str, Any]:
        state = {
            "version": "4.1", "run_id": run_id, "objective": objective, "status": "RUNNING",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "iterations": 0, "tool_calls": 0, "tasks": [t.to_dict() for t in tasks],
            "decisions": [], "tool_logs": [], "operation_journal": [],
        }
        self.save(state)
        return state

    def save(self, state: Dict[str, Any]) -> None:
        state["updated_at"] = datetime.now(timezone.utc).isoformat()
        payload = json.dumps(state, indent=2, sort_keys=True)
        fd, tmp_path = tempfile.mkstemp(dir=str(self.state_file.parent), suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(payload)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp_path, self.state_file)
        except Exception:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
            raise

    def load(self) -> Optional[Dict[str, Any]]:
        if not self.state_file.exists():
            return None
        return json.loads(self.state_file.read_text(encoding="utf-8"))

    def begin_operation(self, state: Dict[str, Any], operation_id: str, task_id: str, operation: str) -> Dict[str, Any]:
        journal = state.setdefault("operation_journal", [])
        existing = next((x for x in journal if x["operation_id"] == operation_id), None)
        if existing:
            if existing["status"] == "SUCCEEDED":
                return existing
            raise AmbiguousOperationError(
                f"Operation {operation_id} is {existing['status']}; reconcile before replay"
            )
        entry = {
            "operation_id": operation_id, "task_id": task_id, "operation": operation,
            "status": "STARTED", "started_at": datetime.now(timezone.utc).isoformat(),
            "completed_at": None, "result": None, "error": None,
        }
        journal.append(entry)
        self.save(state)  # write-ahead: durable before invoking side effects
        return entry

    def complete_operation(self, state: Dict[str, Any], operation_id: str, result: Dict[str, Any]) -> None:
        entry = next((x for x in state.setdefault("operation_journal", []) if x["operation_id"] == operation_id), None)
        if entry is None:
            raise KeyError(f"Unknown operation journal id: {operation_id}")
        if entry["status"] == "SUCCEEDED":
            return
        entry["status"] = "SUCCEEDED"
        entry["completed_at"] = datetime.now(timezone.utc).isoformat()
        entry["result"] = result
        self.save(state)

    def fail_operation(self, state: Dict[str, Any], operation_id: str, error: str) -> None:
        entry = next((x for x in state.setdefault("operation_journal", []) if x["operation_id"] == operation_id), None)
        if entry is None:
            raise KeyError(f"Unknown operation journal id: {operation_id}")
        entry["status"] = "FAILED"
        entry["completed_at"] = datetime.now(timezone.utc).isoformat()
        entry["error"] = error[:1000]
        self.save(state)

    def record_decision(self, state: Dict[str, Any], decision_id: str, summary: str, rationale: str) -> None:
        state.setdefault("decisions", []).append({
            "decision_id": decision_id, "timestamp": datetime.now(timezone.utc).isoformat(),
            "summary": summary, "rationale": rationale,
        })
        self.save(state)

    def record_tool_call(self, state: Dict[str, Any], tool_name: str, ok: bool, detail: str) -> None:
        state["tool_calls"] = int(state.get("tool_calls", 0)) + 1
        state.setdefault("tool_logs", []).append({
            "timestamp": datetime.now(timezone.utc).isoformat(), "tool": tool_name,
            "ok": ok, "detail": detail[:300],
        })
        self.save(state)
