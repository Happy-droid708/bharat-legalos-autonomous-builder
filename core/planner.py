from __future__ import annotations

from typing import Dict, List, Optional

from .state_machine import TaskRecord

PRIORITY_RANK = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}


class DependencyCycleError(ValueError):
    """Raised when task dependencies contain a cycle or missing reference."""


def validate_dependency_dag(tasks: List[TaskRecord]) -> None:
    """Verify all dependency IDs exist and the graph is acyclic."""
    by_id: Dict[str, TaskRecord] = {t.task_id: t for t in tasks}
    for t in tasks:
        for dep in t.deps:
            if dep not in by_id:
                raise DependencyCycleError(f"Task {t.task_id} depends on unknown task {dep}")

    visiting: set[str] = set()
    visited: set[str] = set()

    def dfs(tid: str) -> None:
        if tid in visited:
            return
        if tid in visiting:
            raise DependencyCycleError(f"Dependency cycle detected involving {tid}")
        visiting.add(tid)
        for dep in by_id[tid].deps:
            dfs(dep)
        visiting.remove(tid)
        visited.add(tid)

    for tid in by_id:
        dfs(tid)


def select_next_ready_task(tasks: List[TaskRecord]) -> Optional[TaskRecord]:
    """Select the highest-priority task whose dependencies are all COMPLETED."""
    validate_dependency_dag(tasks)
    completed = {t.task_id for t in tasks if t.state == "COMPLETED"}
    candidates = [
        t for t in tasks
        if t.state in ("READY", "PLANNED", "RETRY_PENDING")
        and all(dep in completed for dep in t.deps)
    ]
    if not candidates:
        return None
    candidates.sort(key=lambda t: (PRIORITY_RANK.get(t.priority, 9), len(t.deps), t.task_id))
    return candidates[0]
