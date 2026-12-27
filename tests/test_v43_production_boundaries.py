from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.container_executor import ContainerAgentExecutor, ContainerPolicy, ContainerPolicyError
from core.process_executor import ProcessExecutionError, SubprocessAgentExecutor


class TestV43ProductionBoundaries(unittest.TestCase):
    def test_subprocess_worker_receives_json_and_returns_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            worker = Path(tmp) / "worker.py"
            worker.write_text(
                "import json,sys\np=json.load(sys.stdin)\nprint(json.dumps({'echo':p['value']}))\n",
                encoding="utf-8",
            )
            executor = SubprocessAgentExecutor(
                tmp, [sys.executable, str(worker)], [sys.executable], timeout_seconds=5
            )
            self.assertEqual(executor({"value": "BNS"})["echo"], "BNS")

    def test_subprocess_rejects_non_allowlisted_executable(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(PermissionError):
                SubprocessAgentExecutor(tmp, [sys.executable, "-V"], [], timeout_seconds=2)

    def test_subprocess_rejects_invalid_worker_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            worker = Path(tmp) / "worker.py"
            worker.write_text("print('not-json')\n", encoding="utf-8")
            executor = SubprocessAgentExecutor(tmp, [sys.executable, str(worker)], [sys.executable])
            with self.assertRaises(ProcessExecutionError):
                executor({})

    def test_container_requires_digest_pinned_image(self):
        with self.assertRaises(ContainerPolicyError):
            ContainerPolicy(image="legalos-agent:latest").validate()

    def test_container_runner_receives_hardened_policy(self):
        seen = {}
        def runner(spec, payload):
            seen.update(spec)
            return {"ok": payload["ok"]}
        executor = ContainerAgentExecutor(
            ContainerPolicy(image="registry.example/agent@sha256:" + "a" * 64), runner
        )
        self.assertEqual(executor({"ok": True}), {"ok": True})
        self.assertEqual(seen["network_mode"], "none")
        self.assertTrue(seen["read_only_rootfs"])
        self.assertEqual(seen["cap_drop"], ["ALL"])
        self.assertFalse(seen["privileged"])


if __name__ == "__main__":
    unittest.main()
