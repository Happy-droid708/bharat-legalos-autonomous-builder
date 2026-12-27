from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
if str(SKILL_ROOT) not in sys.path:
    sys.path.insert(0, str(SKILL_ROOT))

from core.mcp_router import DynamicMCPRouter, ToolSchemaError, ToolSpec
from core.orchestrator import ExecutionBudget, MasterOrchestrator
from core.state_machine import ActorContext, TaskRecord
from core.state_manager import PersistentStateManager


class TestV4OrchestratorAndMCP(unittest.TestCase):
    def test_orchestrator_end_to_end_and_recovery_skips_completed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sm = PersistentStateManager(Path(tmp) / "run_state.json")
            orch = MasterOrchestrator(sm, budget=ExecutionBudget(max_iterations=10))
            impl_actor = ActorContext("agent_impl", "BACKEND_ENGINEER")
            rev_actor = ActorContext("agent_rev", "INDEPENDENT_REVIEWER")

            tasks = [
                TaskRecord(task_id="T1", title="Core", priority="P0", state="PLANNED", evidence={"acceptance_criteria": ["ok"]}),
                TaskRecord(task_id="T2", title="Feature", priority="P1", deps=["T1"], state="PLANNED", evidence={"acceptance_criteria": ["ok"]}),
            ]
            executed: list[str] = []

            def impl_fn(t: TaskRecord) -> dict:
                executed.append(t.task_id)
                return {"modified_files": [f"{t.task_id}.py"]}

            res = orch.run(
                run_id="run-001",
                objective="Build and verify",
                initial_tasks=tasks,
                implement_fn=impl_fn,
                test_fn=lambda t: {"all_passed": True},
                review_fn=lambda t: {"approved": True},
                implementer_actor=impl_actor,
                reviewer_actor=rev_actor,
            )
            self.assertEqual(res["status"], "COMPLETED")
            self.assertEqual(executed, ["T1", "T2"])

            # Simulate interrupted run recovery: T1 COMPLETED, T2 interrupted in IMPLEMENTING
            saved = sm.load()
            saved["tasks"][1]["state"] = "IMPLEMENTING"
            sm.save(saved)
            executed.clear()

            res2 = orch.run(
                run_id="run-001",
                objective="Resume",
                initial_tasks=[],
                implement_fn=impl_fn,
                test_fn=lambda t: {"all_passed": True},
                review_fn=lambda t: {"approved": True},
                implementer_actor=impl_actor,
                reviewer_actor=rev_actor,
            )
            self.assertEqual(res2["status"], "COMPLETED")
            self.assertEqual(res2["recovery"]["skipped_already_done"], ["T1"])
            self.assertEqual(res2["recovery"]["recovered_to_ready"], ["T2"])
            self.assertEqual(executed, ["T2"])

    def test_mcp_router_schema_auth_retry_and_fallback(self) -> None:
        router = DynamicMCPRouter(max_retries=1)
        attempts = {"n": 0}

        def flaky(params: dict) -> str:
            attempts["n"] += 1
            if attempts["n"] == 1:
                raise TimeoutError("transient")
            return f"ok:{params['q']}"

        router.register(ToolSpec(name="primary", required_params=["q"], handler=flaky))
        with self.assertRaises(ToolSchemaError):
            router.invoke("primary", {})

        res = router.invoke("primary", {"q": "BNS"})
        self.assertTrue(res["ok"])
        self.assertEqual(res["attempt"], 2)

        router.register(ToolSpec(name="unauth_mcp", required_params=["q"], auth_required=True, authenticated=False, fallback_tool="primary"))
        fb = router.invoke("unauth_mcp", {"q": "DPDP"})
        self.assertEqual(fb["fallback_from"], "unauth_mcp")
        self.assertEqual(fb["output"], "ok:DPDP")


if __name__ == "__main__":
    unittest.main()
