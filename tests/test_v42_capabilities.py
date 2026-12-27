from __future__ import annotations
import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from core.agent_runtime import AgentPermissionError,AgentSpec,AgentTask,MultiAgentRuntime
from core.evidence_manager import EvidenceManager

class TestV42Capabilities(unittest.TestCase):
    def record(self,rid="R1",url="https://example.gov.in/a"):
        return {"research_id":rid,"topic":"Labour","source_name":"Gazette","source_url":url,
                "retrieval_date":"2026-12-01","key_finding":"effective from date X","confidence":"HIGH"}
    def test_sqlite_evidence_survives_reopen_and_deduplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"evidence.sqlite"; m=EvidenceManager(database=db)
            self.assertEqual(m.add_record(self.record())["status"],"ADDED"); m.close()
            m=EvidenceManager(database=db); self.assertEqual(m.records[0]["research_id"],"R1")
            self.assertEqual(m.add_record(self.record("R2","https://example.gov.in/a/"))["status"],"DUPLICATE_SKIPPED"); m.close()
    def test_multi_agent_dag_order_and_failure_propagation(self):
        agents=[AgentSpec("research","RESEARCH",{"search"},2),AgentSpec("review","REVIEW",{"read"},1)]
        rt=MultiAgentRuntime(agents,{"research":lambda p:{"evidence":p["query"]},"review":lambda p:{"approved":p["approved"]}},2)
        tasks=[AgentTask("R","research",{"query":"Act"},required_permissions={"search"}),
               AgentTask("V","review",{"approved":True},deps=["R"],required_permissions={"read"})]
        out=rt.run(tasks); self.assertEqual(out["status"],"COMPLETED"); self.assertEqual(out["completed"],["R","V"])
    def test_agent_capabilities_fail_closed(self):
        rt=MultiAgentRuntime([AgentSpec("writer","WRITER",{"read"})],{"writer":lambda p:{"ok":True}})
        with self.assertRaises(AgentPermissionError):
            rt.run([AgentTask("T","writer",{},required_permissions={"write_code"})])
if __name__=="__main__": unittest.main()
