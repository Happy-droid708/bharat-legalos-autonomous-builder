from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.mcp_router import DynamicMCPRouter, ToolAuthError, ToolSchemaError, ToolSpec, ToolTimeoutError
from core.orchestrator import ExecutionBudget, MasterOrchestrator
from core.recovery import RecoveryManager
from core.state_machine import ActorContext, TaskRecord
from core.state_manager import AmbiguousOperationError, PersistentStateManager


class TestV41Reliability(unittest.TestCase):
    def test_orchestrator_persists_operation_and_independent_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            manager = PersistentStateManager(Path(tmp) / "run.json")
            runner = MasterOrchestrator(manager, budget=ExecutionBudget(max_iterations=10))
            impl = ActorContext("impl", "BACKEND_ENGINEER")
            reviewer = ActorContext("reviewer", "INDEPENDENT_REVIEWER")
            tasks = [TaskRecord("A", "First", state="PLANNED", evidence={"acceptance_criteria": ["works"]}),
                     TaskRecord("B", "Second", deps=["A"], state="PLANNED", evidence={"acceptance_criteria": ["works"]})]
            ran = []
            result = runner.run("run1", "test", tasks,
                lambda t: (ran.append(t.task_id) or {"modified_files": [t.task_id + ".py"]}),
                lambda t: {"all_passed": True},
                lambda t: {"approved": True, "notes": "diff reviewed"},
                impl, reviewer)
            self.assertEqual(result["status"], "COMPLETED")
            self.assertEqual(ran, ["A", "B"])
            saved = manager.load()
            self.assertEqual(len([x for x in saved["operation_journal"] if x["status"] == "SUCCEEDED"]), 6)

    def test_wal_duplicate_operation_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            manager = PersistentStateManager(Path(tmp) / "run.json")
            state = manager.init_run("r", "o", [])
            manager.begin_operation(state, "op1", "T1", "write")
            with self.assertRaises(AmbiguousOperationError):
                manager.begin_operation(state, "op1", "T1", "write")

    def test_recovery_blocks_uncertain_side_effect(self):
        state = {"run_id": "r", "tasks": [TaskRecord("T1", "write", state="IMPLEMENTING").to_dict()],
                 "operation_journal": [{"operation_id": "op", "task_id": "T1", "status": "STARTED"}]}
        tasks, info = RecoveryManager().reconcile(state)
        self.assertEqual(tasks[0].state, "BLOCKED")
        self.assertEqual(info["blocked_for_reconciliation"], ["T1"])

    def test_mcp_schema_auth_and_safe_retry_policy(self):
        router = DynamicMCPRouter(max_retries=2)
        router.register(ToolSpec("lookup", input_schema={"type": "object", "required": ["q"],
                            "properties": {"q": {"type": "string", "minLength": 1}},
                            "additionalProperties": False}, read_only=True, idempotent=True,
                            handler=lambda p: {"result": p["q"]}))
        with self.assertRaises(ToolSchemaError):
            router.invoke("lookup", {"unexpected": 1})
        self.assertTrue(router.invoke("lookup", {"q": "BNS"})["ok"])

        router.register(ToolSpec("private", required_params=["q"], auth_required=True,
                                 authenticated=False, handler=lambda p: p["q"]))
        with self.assertRaises(ToolAuthError):
            router.invoke("private", {"q": "secret"})

    def test_mcp_timeout_is_not_automatically_replayed(self):
        calls = []
        def slow(params):
            calls.append(1)
            import time
            time.sleep(0.05)
            return "late"
        router = DynamicMCPRouter(max_retries=3)
        router.register(ToolSpec("slow", handler=slow, timeout_seconds=0.001,
                                 read_only=True, idempotent=True))
        with self.assertRaises(ToolTimeoutError):
            router.invoke("slow", {})
        self.assertEqual(len(calls), 1)


if __name__ == "__main__":
    unittest.main()
