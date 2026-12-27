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
    req_cat = json.loads((ROOT / "requirements/functional-requirements/requirements-catalogue.json").read_text(encoding="utf-8"))
    req_ids = sorted(r["id"] for r in req_cat["requirements"])

    nfr_text = (ROOT / "requirements/non-functional-requirements/nfr-spec.md").read_text(encoding="utf-8")
    nfr_ids = sorted(set(re.findall(r"NFR-[A-Z]+-\d{3}", nfr_text)))

    rtm_text = (SKILL_DIR / "references/requirements-traceability-matrix.md").read_text(encoding="utf-8")
    skill_text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    runbook_text = (SKILL_DIR / "references/harness-runbook.md").read_text(encoding="utf-8")

    _validate_frontmatter(skill_text)

    skills_json_path = ROOT / ".agents/skills.json"
    assert skills_json_path.exists(), "Missing .agents/skills.json for workspace skill discovery"
    skills_cfg = json.loads(skills_json_path.read_text(encoding="utf-8"))
    entries = [e.get("path") for e in skills_cfg.get("entries", [])]
    assert "../skills" in entries, f".agents/skills.json must register '../skills', got {entries}"

    bridge_text = (ROOT / "application/backend/harness_bridge.py").read_text(encoding="utf-8")
    allowlisted = re.findall(r'"((?:skills|tests)/[^"]+\.py)"', bridge_text)
    missing_checks = [p for p in allowlisted if not (ROOT / p).exists()]
    assert not missing_checks, f"Allowlisted harness checks missing on disk: {missing_checks}"

    missing_in_rtm_req = [r for r in req_ids if r not in rtm_text]
    missing_in_rtm_nfr = [n for n in nfr_ids if n not in rtm_text]
    missing_in_skill_req = [r for r in req_ids if r not in skill_text]

    assert not missing_in_rtm_req, f"REQ IDs missing from RTM: {missing_in_rtm_req}"
    assert not missing_in_rtm_nfr, f"NFR IDs missing from RTM: {missing_in_rtm_nfr}"
    assert not missing_in_skill_req, f"REQ IDs missing from SKILL.md: {missing_in_skill_req}"
    assert "audit_skill_coverage.py" in runbook_text, "Runbook missing self-audit command"

    statuses = {
        "IMPLEMENTED_VERIFIED": rtm_text.count("`IMPLEMENTED_VERIFIED`"),
        "PARTIAL": rtm_text.count("`PARTIAL`"),
        "NOT_STARTED": rtm_text.count("`NOT_STARTED`"),
    }

    print("SKILL_COVERAGE_AUDIT_PASSED")
    print(f"  discovery_registered=.agents/skills.json -> ../skills")
    print(f"  allowlisted_checks={len(allowlisted)}")
    print(f"  req_ids_covered={len(req_ids)}/{len(req_ids)}")
    print(f"  nfr_ids_covered={len(nfr_ids)}/{len(nfr_ids)}")
    print(f"  status_markers_in_rtm={statuses}")


if __name__ == "__main__":
    main()
