from __future__ import annotations

import sys
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.adapter_resolver import AdapterResolver
from core.evidence_manager import EvidenceManager, EvidenceValidationError
from core.planner import DependencyCycleError, select_next_ready_task, validate_dependency_dag
from core.state_machine import (ActorContext, HumanApprovalRequiredError, InvalidTransitionError,
                                TaskRecord, TaskStateMachine, VerificationSeparationError)


class TestV41Core(unittest.TestCase):
    def setUp(self):
        self.sm = TaskStateMachine()
        self.impl = ActorContext("agent_backend", "BACKEND_ENGINEER")
        self.rev = ActorContext("agent_reviewer", "INDEPENDENT_REVIEWER")
        self.ai = ActorContext("u_ai", "AI_AGENT")
        self.human = ActorContext("u_ca", "CA", is_human=True)

    def test_lifecycle_and_independent_verification(self):
        task = TaskRecord("T1", "Build API")
        self.sm.transition(task, "RESEARCHING", self.impl)
        self.sm.transition(task, "RESEARCH_VALIDATED", self.impl, {"research_evidence_ids": ["R1"]})
        self.sm.transition(task, "PLANNED", self.impl, {"acceptance_criteria": ["HTTP 200"]})
        self.sm.transition(task, "READY", self.impl)
        self.sm.transition(task, "IMPLEMENTING", self.impl)
        task.implementer_id = self.impl.actor_id
        self.sm.transition(task, "TESTING", self.impl, {"modified_files": ["server.py"]})
        self.sm.transition(task, "REVIEWING", self.impl, {"test_results": {"all_passed": True}})
        with self.assertRaises(VerificationSeparationError):
            self.sm.transition(task, "VERIFIED", self.impl, {"review_result": {"approved": True}})
        with self.assertRaises(InvalidTransitionError):
            self.sm.transition(task, "VERIFIED", self.rev)
        self.sm.transition(task, "VERIFIED", self.rev, {"review_result": {"approved": True}})
        self.sm.transition(task, "COMPLETED", self.rev)
        self.assertEqual(task.state, "COMPLETED")

    def test_human_gate_role_and_target_enforced(self):
        task = TaskRecord("T2", "Gated filing")
        self.sm.transition(task, "PLANNED", self.impl, {"acceptance_criteria": ["approval"]})
        self.sm.transition(task, "READY", self.impl)
        self.sm.transition(task, "NEEDS_HUMAN_APPROVAL", self.impl, {"approval_request": "Sign"})
        with self.assertRaises(HumanApprovalRequiredError):
            self.sm.transition(task, "READY", ActorContext("x", "HUMAN", True))
        with self.assertRaises(HumanApprovalRequiredError):
            self.sm.transition(task, "IMPLEMENTING", self.human)
        self.sm.transition(task, "READY", self.human)
        self.assertEqual(task.human_approved_by, "u_ca")

    def test_retry_budget(self):
        task = TaskRecord("T3", "Retry", max_retries=1)
        self.sm.transition(task, "PLANNED", self.impl, {"acceptance_criteria": ["pass"]})
        self.sm.transition(task, "READY", self.impl)
        self.sm.transition(task, "IMPLEMENTING", self.impl)
        self.sm.transition(task, "RETRY_PENDING", self.impl, {"failure_reason": "one"})
        self.sm.transition(task, "IMPLEMENTING", self.impl)
        self.sm.transition(task, "RETRY_PENDING", self.impl, {"failure_reason": "two"})
        self.assertEqual(task.state, "FAILED")

    def test_dependency_dag(self):
        parent = TaskRecord("A", "Parent", priority="P1", state="PLANNED")
        child = TaskRecord("B", "Child", priority="P0", deps=["A"], state="PLANNED")
        self.assertEqual(select_next_ready_task([child, parent]).task_id, "A")
        with self.assertRaises(DependencyCycleError):
            validate_dependency_dag([TaskRecord("X", "X", deps=["Y"]), TaskRecord("Y", "Y", deps=["X"])])

    def test_evidence_dedup_conflict_freshness(self):
        manager = EvidenceManager(max_age_days=30)
        with self.assertRaises(EvidenceValidationError):
            manager.add_record({"research_id": "missing"})
        record = {"research_id": "R1", "topic": "Labour", "source_name": "Gazette",
                  "source_url": "https://example.gov.in/a/", "retrieval_date": "2026-10-01",
                  "key_finding": "effective", "confidence": "HIGH", "stance": "EFFECTIVE"}
        self.assertEqual(manager.add_record(record)["status"], "ADDED")
        self.assertEqual(manager.add_record(dict(record, research_id="R1B", source_url="https://example.gov.in/a"))["status"], "DUPLICATE_SKIPPED")
        manager.add_record(dict(record, research_id="R2", source_url="https://other.gov.in/b", stance="DRAFT"))
        self.assertEqual(len(manager.detect_conflicts()), 1)
        self.assertIn("R1", manager.find_stale_records(as_of=date(2026, 12, 27)))

    def test_adapter_status_is_not_promoted(self):
        adapter = AdapterResolver()
        self.assertEqual(adapter.get_harness("antigravity")["verification_status"], "TESTED_IN_SESSION")
        self.assertEqual(adapter.get_harness("claude_code")["verification_status"], "UNTESTED_IN_THIS_SESSION")


if __name__ == "__main__":
    unittest.main()
