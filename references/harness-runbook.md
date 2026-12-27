# Bharat LegalOS — Harness Execution Runbook (V3.0)

Use this deterministic loop inside any agent harness (Antigravity via `.agents/skills.json`, Claude Code, OpenCode, or LangGraph worker):

## Step 1 — Preflight Discovery
1. Read `research-progress.json`, `SESSION_CONTINUATION.md`, and `deployment/environment-capability-report.json`.
2. Check available MCP servers & plugin auth (`system-design/tool-registry.json`).
3. Confirm runtime stack matches the harness (**Python 3.13 stdlib + SQLite WAL + zero-build HTML/JS** on port `8765`, optional Cloudflare Quick Tunnel via `tunnel_manager.py`; PostgreSQL 16 + `pgvector` + RLS for production).

## Step 2 — Select Next Ready Task
1. Open `skills/bharat-legalos-autonomous-builder/references/requirements-traceability-matrix.md` and `system-design/execution-plan.json`.
2. Pick the **highest-priority unblocked task** (`P0` before `P1` before `P2`) whose dependencies are complete.
3. Never start a `P2` module while `P0` gaps remain unaddressed unless the user explicitly directs it.

## Step 3 — Implement Safely (Reusing Core Modules)
- Always reuse `application/backend/rbac_gates.py` (tenant isolation, ethical walls, legacy Steps `5/7/8` and canonical Steps `6/8/9` hard lock).
- Always reuse `application/backend/legal_regime.py` (bi-temporal dates: `2024-07-01` BNS, `2026-04-01` IT Act 2025, `2025-11-21` / `2026-05-08` Labour Codes, `2025-11-13` / `2026-11-13` / `2027-05-13` DPDP Rules 2025).
- Log every state-changing action to `audit_logs` (append-only + SHA-256 hash chain).
- Never bypass human approval for regulated legal/tax/secretarial/cost/tender submissions.
- Keep external govt portal integrations mocked until authorized.

## Step 4 — Mandatory Verification Gate (After Every Module)
Run `audit_skill_coverage.py` and all allowlisted suites (also exposed via `POST /api/harness/run-checks` in `application/backend/harness_bridge.py`):
```powershell
python skills/bharat-legalos-autonomous-builder/scripts/audit_skill_coverage.py
python -m unittest discover -s tests/security -p "test_*.py"
python -m unittest discover -s tests/workflows -p "test_*.py"
python tests/workflows/test_http_sprint1_4_routes.py
python tests/workflows/test_platform_integration.py
python tests/workflows/test_scale_100plus_clients.py
python tests/legal-accuracy/test_indian_law_kb.py
```
If UI changed, verify `application/frontend/index.html` against `application/backend/server.py` (navigation, Specialist Ops POST forms, `403` RBAC blocks, and `GET /api/audit/verify`).

## Step 5 — Update State & Stop Cleanly
1. Update statuses in `requirements-traceability-matrix.md`, `system-design/execution-plan.json`, and `research-progress.json`.
2. Append any architectural/legal decision to `decision-log.md`.
3. Write a concise execution report in `deployment/release/` or update `SESSION_CONTINUATION.md`.
4. **Exit Criterion:** Stop when the requested task passes all automated + UI checks and zero high-priority defects remain in the touched scope.
