from __future__ import annotations

from typing import Any, Dict, List, Tuple

from .state_machine import TaskRecord


class RecoveryManager:
    """Conservative recovery: never blindly replays an operation with an uncertain outcome."""

    SKIPPABLE_STATES = {"VERIFIED", "COMPLETED", "CANCELLED"}
    ACTIVE_STATES = {"IMPLEMENTING", "TESTING", "REVIEWING", "RESEARCHING"}

    def reconcile(self, saved_state: Dict[str, Any]) -> Tuple[List[TaskRecord], Dict[str, Any]]:
        tasks = [TaskRecord.from_dict(t) for t in saved_state.get("tasks", [])]
        journal = saved_state.get("operation_journal", [])
        recovered: List[str] = []
        skipped: List[str] = []
        blocked: List[str] = []
        dead: List[str] = []
        uncertain_by_task = {
            op.get("task_id") for op in journal
            if op.get("status") == "STARTED"
        }

        for task in tasks:
            if task.state in self.SKIPPABLE_STATES:
                skipped.append(task.task_id)
                continue
            if task.task_id in uncertain_by_task:
                task.state = "BLOCKED"
                task.evidence["blocker_reason"] = (
                    "An operation was durably started but has no completion record. "
                    "Inspect external side effects and explicitly reconcile before retrying."
                )
                blocked.append(task.task_id)
                continue
            if task.state in self.ACTIVE_STATES:
                # Safe to resume only if no side-effecting operation was started.
                if task.retries < task.max_retries:
                    task.retries += 1
                    task.state = "READY"
                    recovered.append(task.task_id)
                else:
                    task.state = "FAILED"
                    task.evidence["failure_reason"] = "Interrupted run exceeded max_retries"
                    dead.append(task.task_id)
            elif task.state == "FAILED":
                dead.append(task.task_id)

        return tasks, {
            "run_id": saved_state.get("run_id"),
            "recovered_to_ready": recovered,
            "skipped_already_done": skipped,
            "blocked_for_reconciliation": blocked,
            "dead_letter_failed": dead,
        }
