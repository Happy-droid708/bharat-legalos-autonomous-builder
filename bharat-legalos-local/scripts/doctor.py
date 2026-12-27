#!/usr/bin/env python3
"""Report local prerequisites; does not install software or contact remote services."""
from __future__ import annotations
import argparse
import json
import os
import platform
import shutil
import sqlite3
import sys
from pathlib import Path

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", default=".bharat-legalos")
    args = parser.parse_args()
    root = Path(args.workspace).expanduser().resolve()
    report = {
        "os": platform.platform(),
        "python": sys.version.split()[0],
        "shell_hints": {
            "powershell": bool(os.environ.get("PSModulePath")),
            "bash": bool(shutil.which("bash")),
        },
        "tools": {
            "git": shutil.which("git"),
            "node": shutil.which("node"),
            "npm": shutil.which("npm"),
            "sqlite": sqlite3.sqlite_version,
        },
        "workspace": str(root),
        "workspace_exists": root.is_dir(),
        "workspace_writable": os.access(root, os.W_OK) if root.exists() else None,
        "network_access_tested": False,
        "browser_mcp_agents": "Harness-dependent; inspect native harness tool registry."
    }
    print(json.dumps(report, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
