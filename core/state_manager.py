from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from .state_machine import TaskRecord


class PersistentStateManager:
    """Manages atomic JSON run state, checkpoints, decision history, and tool logs."""

    def __init__(self, state_file: Path) -> None:
        self.state_file = state_file
        self.state_file.parent.mkdir(parents=True, exist_ok=True)

    def init_run(self, run_id: str, objective: str, tasks: List[TaskRecord]) -> Dict[str, Any]:
        state = {
            "version": "4.0",
            "run_id": run_id,
            "objective": objective,
            "status": "RUNNING",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "iterations": 0,
            "tool_calls": 0,
            "tasks": [t.to_dict() for t in tasks],
            "decisions": [],
            "tool_logs": [],
        }
        self.save(state)
        return state

    def save(self, state: Dict[str, Any]) -> None:
        state["updated_at"] = datetime.now(timezone.utc).isoformat()
        payload = json.dumps(state, indent=2)
        fd, tmp_path = tempfile.mkstemp(dir=str(self.state_file.parent), suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(payload)
            os.replace(tmp_path, self.state_file)
        except Exception:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
            raise

    def load(self) -> Optional[Dict[str, Any]]:
        if not self.state_file.exists():
            return None
        return json.loads(self.state_file.read_text(encoding="utf-8"))

    def record_decision(self, state: Dict[str, Any], decision_id: str, summary: str, rationale: str) -> None:
        state.setdefault("decisions", []).append({
            "decision_id": decision_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "summary": summary,
            "rationale": rationale,
        })
        self.save(state)

    def record_tool_call(self, state: Dict[str, Any], tool_name: str, ok: bool, detail: str) -> None:
        state["tool_calls"] = int(state.get("tool_calls", 0)) + 1
        state.setdefault("tool_logs", []).append({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "tool": tool_name,
            "ok": ok,
            "detail": detail[:300],
        })
        self.save(state)
