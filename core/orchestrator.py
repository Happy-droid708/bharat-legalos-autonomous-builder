from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional

from .planner import select_next_ready_task
from .recovery import RecoveryManager
from .state_machine import ActorContext, TaskRecord, TaskStateMachine
from .state_manager import PersistentStateManager


@dataclass
class ExecutionBudget:
    max_iterations: int = 20
    max_time_seconds: float = 300.0
    max_tool_calls: int = 100


class MasterOrchestrator:
    """Resumable execution loop with durable operation intents and independent review."""

    def __init__(self, state_manager: PersistentStateManager,
                 state_machine: Optional[TaskStateMachine] = None,
                 budget: Optional[ExecutionBudget] = None) -> None:
        self.state_manager = state_manager
        self.sm = state_machine or TaskStateMachine()
        self.budget = budget or ExecutionBudget()
        self.recovery = RecoveryManager()

    def run(self, run_id: str, objective: str, initial_tasks: List[TaskRecord],
            implement_fn: Callable[[TaskRecord], Dict[str, Any]],
            test_fn: Callable[[TaskRecord], Dict[str, Any]],
            review_fn: Callable[[TaskRecord], Dict[str, Any]],
            implementer_actor: ActorContext, reviewer_actor: ActorContext) -> Dict[str, Any]:
        saved = self.state_manager.load()
        if saved and saved.get("run_id") == run_id:
            tasks, recovery_info = self.recovery.reconcile(saved)
            state = saved
            state["tasks"] = [t.to_dict() for t in tasks]
        else:
            tasks = initial_tasks
            state = self.state_manager.init_run(run_id, objective, tasks)
            recovery_info = {"recovered_to_ready": [], "skipped_already_done": [],
                             "blocked_for_reconciliation": [], "dead_letter_failed": []}
        self.state_manager.save(state)

        started = time.monotonic()
        iterations = 0
        while iterations < self.budget.max_iterations:
            if time.monotonic() - started > self.budget.max_time_seconds:
                state["status"] = "STOPPED_TIME_BUDGET"
                break
            if int(state.get("tool_calls", 0)) >= self.budget.max_tool_calls:
                state["status"] = "STOPPED_TOOL_BUDGET"
                break

            task = select_next_ready_task(tasks)
            if task is None:
                all_done = all(t.state in ("COMPLETED", "CANCELLED") for t in tasks)
                has_gate = any(t.state == "NEEDS_HUMAN_APPROVAL" for t in tasks)
                has_blocker = any(t.state == "BLOCKED" for t in tasks)
                state["status"] = ("COMPLETED" if all_done else "PAUSED_HUMAN_GATE" if has_gate
                                   else "PAUSED_RECONCILIATION" if has_blocker else "STOPPED_NO_READY_TASKS")
                break

            iterations += 1
            state["iterations"] = int(state.get("iterations", 0)) + 1
            if task.state == "PLANNED":
                self.sm.transition(task, "READY", implementer_actor, reason="Dependencies satisfied")
                state["tasks"] = [t.to_dict() for t in tasks]
                self.state_manager.save(state)

            if task.requires_human_approval and not task.human_approved_by:
                self.sm.transition(task, "NEEDS_HUMAN_APPROVAL", implementer_actor,
                                   {"approval_request": f"Human approval required before implementing {task.task_id}"},
                                   reason="Pre-execution human gate")
                state["tasks"] = [t.to_dict() for t in tasks]
                self.state_manager.save(state)
                continue

            self.sm.transition(task, "IMPLEMENTING", implementer_actor, reason="Assigned specialist agent")
            task.implementer_id = implementer_actor.actor_id
            state["tasks"] = [t.to_dict() for t in tasks]
            self.state_manager.save(state)

            # Stable operation id. If a process dies after STARTED, recovery blocks
            # rather than replaying a possibly non-idempotent code-writing operation.
            op_id = f"{run_id}:{task.task_id}:implementation:{task.retries}"
            self.state_manager.begin_operation(state, op_id, task.task_id, "implementation")
            try:
                impl_out = implement_fn(task)
                if not isinstance(impl_out, dict):
                    raise TypeError("implement_fn must return a dict")
                self.state_manager.complete_operation(state, op_id, impl_out)
            except Exception as exc:
                self.state_manager.fail_operation(state, op_id, f"{type(exc).__name__}: {exc}")
                self.sm.transition(task, "RETRY_PENDING", implementer_actor,
                                   {"failure_reason": f"Implementation failed: {type(exc).__name__}: {exc}"})
                state["tasks"] = [t.to_dict() for t in tasks]
                self.state_manager.save(state)
                continue
            self.state_manager.record_tool_call(state, "implement_fn", True, str(impl_out))

            self.sm.transition(task, "TESTING", implementer_actor,
                               {"modified_files": impl_out.get("modified_files", [])})
            state["tasks"] = [t.to_dict() for t in tasks]
            self.state_manager.save(state)
            test_op = f"{run_id}:{task.task_id}:test:{task.retries}"
            self.state_manager.begin_operation(state, test_op, task.task_id, "test")
            try:
                test_out = test_fn(task)
                if not isinstance(test_out, dict):
                    raise TypeError("test_fn must return a dict")
                self.state_manager.complete_operation(state, test_op, test_out)
            except Exception as exc:
                self.state_manager.fail_operation(state, test_op, f"{type(exc).__name__}: {exc}")
                test_out = {"all_passed": False, "error": f"{type(exc).__name__}: {exc}"}
            self.state_manager.record_tool_call(state, "test_fn", bool(test_out.get("all_passed")), str(test_out))

            if test_out.get("all_passed") is not True:
                self.sm.transition(task, "RETRY_PENDING", implementer_actor,
                                   {"failure_reason": "Tests failed", "test_results": test_out})
                state["tasks"] = [t.to_dict() for t in tasks]
                self.state_manager.save(state)
                continue

            self.sm.transition(task, "REVIEWING", implementer_actor, {"test_results": test_out})
            state["tasks"] = [t.to_dict() for t in tasks]
            self.state_manager.save(state)
            review_op = f"{run_id}:{task.task_id}:review:{task.retries}"
            self.state_manager.begin_operation(state, review_op, task.task_id, "review")
            try:
                review_out = review_fn(task)
                if not isinstance(review_out, dict):
                    raise TypeError("review_fn must return a dict")
                self.state_manager.complete_operation(state, review_op, review_out)
            except Exception as exc:
                self.state_manager.fail_operation(state, review_op, f"{type(exc).__name__}: {exc}")
                review_out = {"approved": False, "notes": f"{type(exc).__name__}: {exc}"}
            self.state_manager.record_tool_call(state, "review_fn", review_out.get("approved") is True, str(review_out))

            if review_out.get("approved") is not True:
                self.sm.transition(task, "IMPLEMENTING", reviewer_actor, reason="Independent review requested fixes")
                self.sm.transition(task, "RETRY_PENDING", reviewer_actor,
                                   {"failure_reason": review_out.get("notes", "Review rejected")})
                state["tasks"] = [t.to_dict() for t in tasks]
                self.state_manager.save(state)
                continue

            self.sm.transition(task, "VERIFIED", reviewer_actor,
                               {"review_result": review_out}, reason="Independent review passed")
            self.sm.transition(task, "COMPLETED", reviewer_actor, reason="Acceptance criteria verified")
            state["tasks"] = [t.to_dict() for t in tasks]
            self.state_manager.save(state)
        else:
            state["status"] = "STOPPED_MAX_ITERATIONS"

        state["tasks"] = [t.to_dict() for t in tasks]
        self.state_manager.save(state)
        return {"run_id": run_id, "status": state["status"], "iterations": state["iterations"],
                "recovery": recovery_info, "tasks": state["tasks"]}
