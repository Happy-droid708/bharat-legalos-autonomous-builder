# Bharat LegalOS — Harness Execution Runbook (V2.0)

Use this deterministic loop inside any agent harness (Antigravity, Claude Code, OpenCode, or LangGraph worker):

## Step 1 — Preflight Discovery
1. Read `research-progress.json` and `deployment/environment-capability-report.json`.
2. Check available MCP servers & plugin auth (`system-design/tool-registry.json`; in Antigravity call `list_plugin_accounts`).
3. Confirm runtime stack matches the harness (currently **Python 3.13 stdlib + SQLite WAL + zero-build HTML/JS**; PostgreSQL 16 + `pgvector` + RLS when Postgres/Supabase is active).

## Step 2 — Select Next Ready Task
1. Open `skills/bharat-legalos-autonomous-builder/references/requirements-traceability-matrix.md` and `system-design/execution-plan.json`.
2. Pick the **highest-priority unblocked task** (`P0` before `P1` before `P2`) whose dependencies are complete.
3. Never start a `P2` module while `P0` gaps remain unaddressed unless the user explicitly directs it.

## Step 3 — Implement Safely (Reusing Core Modules)
- Always reuse `application/backend/rbac_gates.py` (tenant isolation + Steps `5/7/8` hard lock).
- Always reuse `application/backend/legal_regime.py` (bi-temporal dates: `2024-07-01` BNS, `2026-04-01` IT Act 2025, `2025-11-21` / `2026-05-08` Labour Codes, `2025-11-13` / `2026-11-13` / `2027-05-13` DPDP Rules 2025).
- Log every state-changing action to `audit_logs` (append-only).
- Never bypass human approval for regulated legal/tax/secretarial/cost/tender submissions.
- Keep external govt portal integrations mocked until authorized.

## Step 4 — Mandatory Verification Gate (After Every Module)
Run all checks with strict exit-code verification:
```powershell
python skills/bharat-legalos-autonomous-builder/scripts/audit_skill_coverage.py
python tests/research-quality/validate_phase1.py
python tests/research-quality/validate_phase2.py
python tests/research-quality/validate_phase3.py
python tests/research-quality/validate_phase4.py
python tests/research-quality/validate_phase5.py
python tests/research-quality/validate_phase6.py
python tests/research-quality/validate_phase7.py
python tests/security/test_core_guards.py
python tests/workflows/test_platform_integration.py
```
If UI changed, restart `application/backend/server.py` (default port `8765`) and verify navigation, error states, and `403` RBAC blocks in a real browser.

## Step 5 — Update State & Stop Cleanly
1. Update statuses in `requirements-traceability-matrix.md`, `system-design/execution-plan.json`, and `research-progress.json`.
2. Append any architectural/legal decision to `decision-log.md`.
3. Write a concise execution report in `deployment/release/` with exact command outputs and remaining gaps.
4. **Exit Criterion:** Stop when the requested task passes all automated + UI checks and zero high-priority defects remain in the touched scope.
