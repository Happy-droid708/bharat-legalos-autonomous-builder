---
name: bharat-legalos-autonomous-builder
description: Complete requirement-driven autonomous harness skill for Bharat LegalOS covering all 20 REQ-* functional requirements, 9 NFR-* non-functional requirements, bi-temporal Indian legal regimes (BNS, IT Act 2025 Tax Year, 4 Labour Codes, DPDP Rules 2025), strict tenant isolation, human approval gates (Steps 5/7/8), MCP discovery, browser validation, and regression testing.
version: "2.0"
---

# Bharat LegalOS Autonomous Builder (Harness Skill V2.0)

## When to Activate
Activate whenever planning, auditing, building, testing, or reviewing **any** Bharat LegalOS module, research artifact, API, database migration, UI screen, or deployment workflow.

## Mandatory References (Read First)
- Requirements & Live Gap Analysis: `references/requirements-traceability-matrix.md` (covers all **20 `REQ-*`** and **9 `NFR-*`**)
- Step-by-Step Execution Loop: `references/harness-runbook.md`
- Harness Adapters:
  - `adapters/antigravity.md` — **`TESTED_IN_SESSION`**
  - `adapters/claude-code.md` — `UNTESTED_IN_THIS_SESSION`
  - `adapters/opencode.md` — `UNTESTED_IN_THIS_SESSION`
- Coverage Verification Script: `scripts/audit_skill_coverage.py`

## Non-Negotiable Architecture & Safety Laws
1. **Research → Evidence → Validation → Build → Test:** Never fabricate citations, fees, effective dates, pricing, or tool outputs.
2. **Hard Human Gates (`REQ-AGT-001`, `D19`):** AI agents may **never** execute Steps **5 (Review)**, **7 (Approval)**, or **8 (Submission)**. Only the licensed human role (`ADVOCATE`, `CA`, `CS`, `CMA`, `AUTHORIZED_SIGNATORY`) may resume gated transitions.
3. **Strict Tenant Isolation (`REQ-AUTH-001`, `NFR-SEC-001`):** Every query and mutation must filter by `tenant_id` (and enforce ethical walls on conflicted matters).
4. **Append-Only Auditability (`REQ-AUD-001`, `NFR-AUD-001`):** Never allow `UPDATE` or `DELETE` on `audit_logs`; log every gate decision, entity trigger, and consent withdrawal.
5. **Bi-Temporal Legal Accuracy (`REQ-RAG-001`, `REQ-TAX-001`, `REQ-ADV-001`, `REQ-LAB-001`, `REQ-DPDP-001`):**
   - `D02`: `IPC/CrPC/IEA` (< `2024-07-01`) vs `BNS/BNSS/BSA` (≥ `2024-07-01`)
   - `D07`: `Income-tax Act, 1961 (PY/AY)` (< `2026-04-01`) vs `Income-tax Act, 2025 (Unified Tax Year)` (≥ `2026-04-01`)
   - `D14`: `4 Labour Codes` effective `2025-11-21`, Central Rules `2026-05-08`; **always check State Rules separately**
   - `D18`: `DPDP Rules, 2025 (G.S.R. 846(E))` phased (`2025-11-13` DPBI → `2026-11-13` Consent Managers → `2027-05-13` Core Data Fiduciary)
   - `D20`: Exclude `PROPOSED` bills (e.g. `Arbitration Amendment Bill, 2024`) from default compliance queries
6. **Harness-Native Stack Discipline:** Reuse the verified local stack (`Python 3.13 stdlib + SQLite WAL + zero-build HTML/JS` on port `8765`) when Docker/Postgres/Redis are absent. Keep repository interfaces swappable to PostgreSQL 16 + `pgvector` + RLS.
7. **Dynamic MCP Routing & Secrets Safety:** Check `system-design/tool-registry.json` and auth state before invoking cloud MCPs. Never print or commit secrets. Never submit live government filings or real financial transactions.

## Requirement Routing Map (All 20 `REQ-*`)
- **Foundation & Security (`P0`):** `REQ-AUTH-001`, `REQ-CORE-001`, `REQ-AUD-001`, `REQ-DPDP-001`, `REQ-AGT-001` → `application/backend/rbac_gates.py`, `db.py`, `services.py`
- **Bi-Temporal Knowledge (`P0`):** `REQ-RAG-001` → `application/backend/legal_regime.py`, `services.py:search_legal_provisions`
- **Litigation & Tax Core (`P0`):** `REQ-ADV-001`, `REQ-GST-001`, `REQ-TAX-001`, `REQ-ROC-001` → `services.py`, `server.py`, `index.html`
- **Operational Breadth (`P1`):** `REQ-CA-001`, `REQ-CS-001`, `REQ-LAB-001`, `REQ-LIC-001`, `REQ-BNK-001`, `REQ-TND-001`, `REQ-BILL-001` → next sprint modules per `system-design/execution-plan.json`
- **Specialist Expansion (`P2`):** `REQ-CMA-001`, `REQ-IBC-001`, `REQ-IP-001` → post-P0/P1 completion

## Automated Verification Command
Run `python skills/bharat-legalos-autonomous-builder/scripts/audit_skill_coverage.py` plus all 9 suites in `tests/` before claiming any requirement complete.

## Error Recovery & Stop Conditions
- Fix root causes (never weaken security assertions or fake passing outputs).
- Escalate unsigned MCP plugins, CAPTCHAs, or blocked origins to the user instead of working around them.
- Record every completed cycle in `deployment/release/` and stop cleanly when exit criteria pass.
