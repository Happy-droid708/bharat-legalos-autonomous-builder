from __future__ import annotations

from typing import Any, Dict, List, Tuple

from .state_machine import TaskRecord


class RecoveryManager:
    """Restores interrupted runs without repeating already verified/completed tasks."""

    ACTIVE_INTERRUPTED_STATES = {"RESEARCHING", "IMPLEMENTING", "TESTING", "REVIEWING"}
    SKIPPABLE_STATES = {"VERIFIED", "COMPLETED", "CANCELLED"}

    def reconcile(self, saved_state: Dict[str, Any]) -> Tuple[List[TaskRecord], Dict[str, Any]]:
        tasks = [TaskRecord.from_dict(t) for t in saved_state.get("tasks", [])]
        recovered_ids: List[str] = []
        skipped_ids: List[str] = []
        dead_letter_ids: List[str] = []

        for t in tasks:
            if t.state in self.SKIPPABLE_STATES:
                skipped_ids.append(t.task_id)
                continue
            if t.state in self.ACTIVE_INTERRUPTED_STATES:
                if t.retries < t.max_retries:
                    t.retries += 1
                    t.state = "READY"
                    recovered_ids.append(t.task_id)
                else:
                    t.state = "FAILED"
                    t.evidence["failure_reason"] = "Interrupted run exceeded max_retries"
                    dead_letter_ids.append(t.task_id)
            elif t.state == "FAILED":
                dead_letter_ids.append(t.task_id)

        summary = {
            "run_id": saved_state.get("run_id"),
            "recovered_to_ready": recovered_ids,
            "skipped_already_done": skipped_ids,
            "dead_letter_failed": dead_letter_ids,
        }
        return tasks, summary
