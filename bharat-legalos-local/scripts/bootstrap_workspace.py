#!/usr/bin/env python3
"""Create the local Bharat LegalOS workspace without overwriting user data."""
from __future__ import annotations
import argparse
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

DIRECTORIES = [
    "00-governance", "01-research", "02-sources", "03-evidence",
    "04-knowledge-base", "05-rag", "06-requirements", "07-architecture",
    "08-implementation", "09-tests", "10-reviews", "11-reports",
    "12-archive", "state",
]

def atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
    except Exception:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", default=".bharat-legalos", help="Workspace directory")
    args = parser.parse_args()
    root = Path(args.workspace).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    for name in DIRECTORIES:
        (root / name).mkdir(parents=True, exist_ok=True)

    run_file = root / "state" / "run.json"
    if not run_file.exists():
        state = {
            "schema_version": 1, "run_id": None, "task": None,
            "current_phase": "not_started", "completed_phases": [],
            "pending_work": [], "workspace": str(root),
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "last_verified_checkpoint": None
        }
        atomic_write(run_file, json.dumps(state, indent=2) + "\n")
    journal = root / "state" / "journal.jsonl"
    if not journal.exists():
        atomic_write(journal, "")
    readme = root / "README.md"
    if not readme.exists():
        atomic_write(readme, "# Bharat LegalOS Workspace\n\nLocal project artifacts. Keep secrets and confidential case data out of version control.\n")
    print(f"Workspace ready: {root}")
    print(f"Directories ensured: {len(DIRECTORIES)}")
    print("Existing files were not overwritten.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
