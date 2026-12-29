from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, Mapping, Sequence


class ProcessExecutionError(RuntimeError):
    pass


class SubprocessAgentExecutor:
    """Runs a trusted, fixed worker command in a separate OS process.

    This is process separation, NOT a security sandbox. Use ContainerAgentExecutor
    with a hardened OCI runtime for untrusted code or agents.
    """

    def __init__(
        self,
        workspace: str | Path,
        command: Sequence[str],
        allowed_executables: Sequence[str],
        timeout_seconds: int = 120,
        max_output_bytes: int = 1_000_000,
        environment: Mapping[str, str] | None = None,
    ) -> None:
        if not command:
            raise ValueError("Worker command cannot be empty")
        if timeout_seconds < 1 or max_output_bytes < 1:
            raise ValueError("Timeout and output limit must be positive")
        self.workspace = Path(workspace).resolve()
        executable = str(Path(command[0]).resolve())
        allowed = {str(Path(p).resolve()) for p in allowed_executables}
        if executable not in allowed:
            raise PermissionError("Worker executable is not allowlisted")
        self.command = [executable, *command[1:]]
        self.timeout_seconds = timeout_seconds
        self.max_output_bytes = max_output_bytes
        self.environment = dict(environment or {})

    def __call__(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        input_bytes = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        env = {k: v for k, v in os.environ.items() if k in ("PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP")}
        env.update(self.environment)
        with tempfile.TemporaryFile() as stdout_file, tempfile.TemporaryFile() as stderr_file:
            kwargs: Dict[str, Any] = {
                "cwd": str(self.workspace), "env": env, "stdin": subprocess.PIPE,
                "stdout": stdout_file, "stderr": stderr_file, "shell": False,
            }
            if os.name == "nt":
                kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
            else:
                kwargs["start_new_session"] = True
            proc = subprocess.Popen(self.command, **kwargs)
            try:
                proc.communicate(input=input_bytes, timeout=self.timeout_seconds)
            except subprocess.TimeoutExpired as exc:
                if os.name == "nt":
                    proc.kill()
                else:
                    os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
                raise ProcessExecutionError("Agent worker timed out and was terminated") from exc
            stdout_file.seek(0, os.SEEK_END)
            stdout_size = stdout_file.tell()
            stderr_file.seek(0, os.SEEK_END)
            stderr_size = stderr_file.tell()
            if stdout_size > self.max_output_bytes or stderr_size > self.max_output_bytes:
                raise ProcessExecutionError("Agent worker output exceeded configured limit")
            stdout_file.seek(0)
            stderr_file.seek(0)
            stdout = stdout_file.read().decode("utf-8", errors="replace")
            stderr = stderr_file.read().decode("utf-8", errors="replace")
        if proc.returncode != 0:
            raise ProcessExecutionError(f"Agent worker exited {proc.returncode}: {stderr[:2000]}")
        try:
            result = json.loads(stdout)
        except json.JSONDecodeError as exc:
            raise ProcessExecutionError("Agent worker must write one JSON object to stdout") from exc
        if not isinstance(result, dict):
            raise ProcessExecutionError("Agent worker output must be a JSON object")
        return result
