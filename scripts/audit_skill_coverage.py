from __future__ import annotations

import json
import re
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
ROOT = SKILL_DIR.parents[1]


def _validate_frontmatter(skill_text: str) -> None:
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", skill_text, re.DOTALL)
    assert m, "SKILL.md missing YAML frontmatter"
    fm = m.group(1)
    assert re.search(r"^name:\s*bharat-legalos-autonomous-builder\s*$", fm, re.MULTILINE), "SKILL.md frontmatter missing valid name"
    assert re.search(r"^description:\s*\S+", fm, re.MULTILINE), "SKILL.md frontmatter missing description"


def main() -> None:
    skill_text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    rtm_text = (SKILL_DIR / "references/requirements-traceability-matrix.md").read_text(encoding="utf-8")
    runbook_text = (SKILL_DIR / "references/harness-runbook.md").read_text(encoding="utf-8")

    _validate_frontmatter(skill_text)
    assert "audit_skill_coverage.py" in runbook_text, "Runbook missing self-audit command"

    # Validate internal V4.0 skill artifacts (works in both monorepo and standalone repo)
    for rel in (
        "system-design/architecture.md",
        "system-design/task-state-machine.json",
        "system-design/agent-registry.json",
        "adapters/capabilities.json",
        "core/orchestrator.py",
        "core/state_machine.py",
        "core/planner.py",
        "core/state_manager.py",
        "core/recovery.py",
        "core/evidence_manager.py",
        "core/mcp_router.py",
        "core/policy_engine.py",
        "core/adapter_resolver.py",
    ):
        assert (SKILL_DIR / rel).exists(), f"Missing V4.0 artifact: {rel}"

    req_path = ROOT / "requirements/functional-requirements/requirements-catalogue.json"
    nfr_path = ROOT / "requirements/non-functional-requirements/nfr-spec.md"
    bridge_path = ROOT / "application/backend/harness_bridge.py"
    skills_json_path = ROOT / ".agents/skills.json"

    mode = "MONOREPO" if req_path.exists() and nfr_path.exists() else "STANDALONE"
    req_cov = "UNAVAILABLE (standalone)"
    nfr_cov = "UNAVAILABLE (standalone)"
    allowlisted_count = 0

    if mode == "MONOREPO":
        req_cat = json.loads(req_path.read_text(encoding="utf-8"))
        req_ids = sorted(r["id"] for r in req_cat["requirements"])
        nfr_ids = sorted(set(re.findall(r"NFR-[A-Z]+-\d{3}", nfr_path.read_text(encoding="utf-8"))))

        missing_in_rtm_req = [r for r in req_ids if r not in rtm_text]
        missing_in_rtm_nfr = [n for n in nfr_ids if n not in rtm_text]
        missing_in_skill_req = [r for r in req_ids if r not in skill_text]
        assert not missing_in_rtm_req, f"REQ IDs missing from RTM: {missing_in_rtm_req}"
        assert not missing_in_rtm_nfr, f"NFR IDs missing from RTM: {missing_in_rtm_nfr}"
        assert not missing_in_skill_req, f"REQ IDs missing from SKILL.md: {missing_in_skill_req}"
        req_cov = f"{len(req_ids)}/{len(req_ids)}"
        nfr_cov = f"{len(nfr_ids)}/{len(nfr_ids)}"

        if skills_json_path.exists():
            skills_cfg = json.loads(skills_json_path.read_text(encoding="utf-8"))
            entries = [e.get("path") for e in skills_cfg.get("entries", [])]
            assert "../skills" in entries, f".agents/skills.json must register '../skills', got {entries}"

        if bridge_path.exists():
            allowlisted = re.findall(r'"((?:skills|tests)/[^"]+\.py)"', bridge_path.read_text(encoding="utf-8"))
            missing_checks = [p for p in allowlisted if not (ROOT / p).exists()]
            assert not missing_checks, f"Allowlisted harness checks missing on disk: {missing_checks}"
            allowlisted_count = len(allowlisted)

    statuses = {
        "IMPLEMENTED_VERIFIED": rtm_text.count("`IMPLEMENTED_VERIFIED`"),
        "PARTIAL": rtm_text.count("`PARTIAL`"),
        "NOT_STARTED": rtm_text.count("`NOT_STARTED`"),
    }

    print("SKILL_COVERAGE_AUDIT_PASSED")
    print(f"  mode={mode}")
    print(f"  allowlisted_checks={allowlisted_count}")
    print(f"  req_ids_covered={req_cov}")
    print(f"  nfr_ids_covered={nfr_cov}")
    print(f"  status_markers_in_rtm={statuses}")


if __name__ == "__main__":
    main()
