from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

SKILL_ROOT = Path(__file__).resolve().parents[1]
CAPABILITIES_PATH = SKILL_ROOT / "adapters" / "capabilities.json"


class AdapterResolver:
    """Resolves abstract harness capabilities to concrete tool names per environment."""

    def __init__(self, caps_path: Path = CAPABILITIES_PATH) -> None:
        self.data = json.loads(caps_path.read_text(encoding="utf-8"))

    def get_harness(self, harness_name: str) -> Dict[str, Any]:
        harnesses = self.data["harnesses"]
        if harness_name not in harnesses:
            raise KeyError(f"Unsupported harness adapter: {harness_name}")
        return harnesses[harness_name]

    def resolve_tool(self, harness_name: str, capability: str) -> str:
        harness = self.get_harness(harness_name)
        caps = harness["capabilities"]
        if capability not in caps:
            raise KeyError(f"Capability '{capability}' not defined for {harness_name}")
        return caps[capability]
