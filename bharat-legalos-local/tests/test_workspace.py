import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOOTSTRAP = ROOT / "scripts" / "bootstrap_workspace.py"
DOCTOR = ROOT / "scripts" / "doctor.py"

class WorkspaceTests(unittest.TestCase):
    def test_bootstrap_creates_layout_and_state(self):
        with tempfile.TemporaryDirectory() as temp:
            workspace = Path(temp) / "workspace"
            result = subprocess.run(
                [sys.executable, str(BOOTSTRAP), "--workspace", str(workspace)],
                capture_output=True, text=True, check=True
            )
            self.assertIn("Workspace ready", result.stdout)
            state = json.loads((workspace / "state" / "run.json").read_text(encoding="utf-8"))
            self.assertEqual(state["current_phase"], "not_started")
            self.assertTrue((workspace / "03-evidence").is_dir())
            self.assertTrue((workspace / "state" / "journal.jsonl").exists())

    def test_bootstrap_is_idempotent_and_preserves_files(self):
        with tempfile.TemporaryDirectory() as temp:
            workspace = Path(temp) / "workspace"
            workspace.mkdir()
            marker = workspace / "keep.txt"
            marker.write_text("preserve", encoding="utf-8")
            subprocess.run([sys.executable, str(BOOTSTRAP), "--workspace", str(workspace)], check=True)
            subprocess.run([sys.executable, str(BOOTSTRAP), "--workspace", str(workspace)], check=True)
            self.assertEqual(marker.read_text(encoding="utf-8"), "preserve")

    def test_doctor_emits_json(self):
        with tempfile.TemporaryDirectory() as temp:
            workspace = Path(temp) / "workspace"
            subprocess.run([sys.executable, str(BOOTSTRAP), "--workspace", str(workspace)], check=True)
            result = subprocess.run(
                [sys.executable, str(DOCTOR), "--workspace", str(workspace)],
                capture_output=True, text=True, check=True
            )
            report = json.loads(result.stdout)
            self.assertTrue(report["workspace_exists"])
            self.assertTrue(report["workspace_writable"])
            self.assertFalse(report["network_access_tested"])

if __name__ == "__main__":
    unittest.main()
