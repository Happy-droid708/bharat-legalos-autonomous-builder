from __future__ import annotations

import sys
import unittest
from datetime import date
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
if str(SKILL_ROOT) not in sys.path:
    sys.path.insert(0, str(SKILL_ROOT))

from core.adapter_resolver import AdapterResolver
from core.evidence_manager import EvidenceManager, EvidenceValidationError
from core.planner import DependencyCycleError, select_next_ready_task, validate_dependency_dag
from core.state_machine import (
    ActorContext,
    HumanApprovalRequiredError,
    InvalidTransitionError,
    TaskRecord,
    TaskStateMachine,
    VerificationSeparationError,
)


class TestV4Core(unittest.TestCase):
    def setUp(self) -> None:
        self.sm = TaskStateMachine()
        self.impl = ActorContext("agent_backend", "BACKEND_ENGINEER", is_human=False)
        self.rev = ActorContext("agent_reviewer", "INDEPENDENT_REVIEWER", is_human=False)
        self.ai = ActorContext("u_ai_1", "AI_AGENT", is_human=False)
        self.human = ActorContext("u_ca_1", "CA", is_human=True)

    def test_full_valid_lifecycle_and_self_verification_block(self) -> None:
        t = TaskRecord(task_id="T1", title="Build API", priority="P0")
        self.sm.transition(t, "RESEARCHING", self.impl)
        self.sm.transition(t, "RESEARCH_VALIDATED", self.impl, {"research_evidence_ids": ["RES-1"]})
        self.sm.transition(t, "PLANNED", self.impl, {"acceptance_criteria": ["HTTP 200"]})
        self.sm.transition(t, "READY", self.impl)
        self.sm.transition(t, "IMPLEMENTING", self.impl)
        t.implementer_id = self.impl.actor_id
        self.sm.transition(t, "TESTING", self.impl, {"modified_files": ["server.py"]})
        self.sm.transition(t, "REVIEWING", self.impl, {"test_results": {"all_passed": True}})

        with self.assertRaises(VerificationSeparationError):
            self.sm.transition(t, "VERIFIED", self.impl)

        self.sm.transition(t, "VERIFIED", self.rev)
        self.sm.transition(t, "COMPLETED", self.rev)
        self.assertEqual(t.state, "COMPLETED")
        self.assertEqual(t.reviewer_id, self.rev.actor_id)

    def test_invalid_jump_and_human_gate_enforcement(self) -> None:
        t = TaskRecord(task_id="T2", title="Gated Filing")
        with self.assertRaises(InvalidTransitionError):
            self.sm.transition(t, "COMPLETED", self.rev)

        self.sm.transition(t, "PLANNED", self.impl, {"acceptance_criteria": ["Gate"]})
        self.sm.transition(t, "READY", self.impl)
        self.sm.transition(t, "NEEDS_HUMAN_APPROVAL", self.impl, {"approval_request": "Sign off"})

        with self.assertRaises(HumanApprovalRequiredError):
            self.sm.transition(t, "READY", self.ai)

        self.sm.transition(t, "READY", self.human)
        self.assertEqual(t.human_approved_by, "u_ca_1")

    def test_retry_budget_exhaustion_moves_to_failed(self) -> None:
        t = TaskRecord(task_id="T3", title="Flaky Task", max_retries=1)
        self.sm.transition(t, "PLANNED", self.impl, {"acceptance_criteria": ["Pass"]})
        self.sm.transition(t, "READY", self.impl)
        self.sm.transition(t, "IMPLEMENTING", self.impl)
        self.sm.transition(t, "RETRY_PENDING", self.impl, {"failure_reason": "err1"})
        self.assertEqual(t.state, "RETRY_PENDING")
        self.sm.transition(t, "IMPLEMENTING", self.impl)
        self.sm.transition(t, "RETRY_PENDING", self.impl, {"failure_reason": "err2"})
        self.assertEqual(t.state, "FAILED")

    def test_planner_dag_priority_and_cycle_detection(self) -> None:
        t1 = TaskRecord(task_id="A", title="Base", priority="P1", state="PLANNED")
        t2 = TaskRecord(task_id="B", title="Child", priority="P0", deps=["A"], state="PLANNED")
        picked = select_next_ready_task([t2, t1])
        self.assertEqual(picked.task_id, "A")

        c1 = TaskRecord(task_id="X", title="X", deps=["Y"])
        c2 = TaskRecord(task_id="Y", title="Y", deps=["X"])
        with self.assertRaises(DependencyCycleError):
            validate_dependency_dag([c1, c2])

    def test_evidence_manager_dedup_conflict_and_staleness(self) -> None:
        em = EvidenceManager(max_age_days=30)
        with self.assertRaises(EvidenceValidationError):
            em.add_record({"research_id": "R0"})

        r1 = {
            "research_id": "R1",
            "topic": "Labour Rules",
            "source_name": "Gazette",
            "source_url": "https://egazette.gov.in/1/",
            "retrieval_date": "2026-10-01",
            "key_finding": "Effective 2025-11-21",
            "confidence": "HIGH",
            "stance": "EFFECTIVE",
        }
        self.assertEqual(em.add_record(r1)["status"], "ADDED")
        r_dup = dict(r1, research_id="R1_DUP", source_url="https://egazette.gov.in/1")
        self.assertEqual(em.add_record(r_dup)["status"], "DUPLICATE_SKIPPED")

        r_conf = dict(r1, research_id="R2", source_url="https://other.gov.in/2", key_finding="Draft only", stance="DRAFT")
        em.add_record(r_conf)
        self.assertEqual(len(em.detect_conflicts()), 1)
        self.assertIn("R1", em.find_stale_records(as_of=date(2026, 12, 27)))

    def test_adapter_resolver_truthful_status(self) -> None:
        ar = AdapterResolver()
        self.assertEqual(ar.get_harness("antigravity")["verification_status"], "TESTED_IN_SESSION")
        self.assertEqual(ar.get_harness("claude_code")["verification_status"], "UNTESTED_IN_THIS_SESSION")
        self.assertEqual(ar.resolve_tool("antigravity", "run_shell"), "run_command")
        self.assertEqual(ar.resolve_tool("claude_code", "run_shell"), "Bash")


if __name__ == "__main__":
    unittest.main()
