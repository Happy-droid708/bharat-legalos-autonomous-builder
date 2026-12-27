---
name: bharat-legalos-autonomous-builder
description: >-
  Requirement-driven autonomous harness skill (V4.0) for Bharat LegalOS and
  compatible software projects. Provides a formal 16-state execution engine,
  dependency DAG planner, checkpoint recovery, evidence manager, dynamic MCP
  router, security policy engine, and cross-harness adapters (Antigravity,
  Claude Code, OpenCode).
version: "4.0"
---

# Bharat LegalOS Autonomous Builder (Harness Skill V4.0)

## When to Activate
Activate whenever planning, auditing, building, testing, recovering, or reviewing **any** Bharat LegalOS module, research artifact, API, database migration, UI screen, or deployment workflow.

## V4.0 Architecture & References (Progressive Disclosure)
- **System Architecture:** [system-design/architecture.md](./system-design/architecture.md)
- **Formal State Machine:** [system-design/task-state-machine.md](./system-design/task-state-machine.md) & [task-state-machine.json](./system-design/task-state-machine.json)
- **Agent Registry (13 Roles):** [system-design/agent-registry.json](./system-design/agent-registry.json)
- **Requirements Traceability (20 `REQ-*`, 9 `NFR-*`):** [references/requirements-traceability-matrix.md](./references/requirements-traceability-matrix.md)
- **Operational Runbook (Install, Usage, Recovery, Security):** [references/harness-runbook.md](./references/harness-runbook.md)
- **Cross-Harness Capability Matrix:** [adapters/capabilities.json](./adapters/capabilities.json) ([antigravity.md](./adapters/antigravity.md), [claude-code.md](./adapters/claude-code.md), [opencode.md](./adapters/opencode.md))
- **Executable Core (`core/`):** `orchestrator.py`, `state_machine.py`, `planner.py`, `state_manager.py`, `recovery.py`, `evidence_manager.py`, `mcp_router.py`, `policy_engine.py`, `adapter_resolver.py`

## Non-Negotiable Safety & LegalOS Laws
1. **Research → Evidence → Plan → Build → Test → Independent Review:** Never fabricate citations, fees, effective dates, or test outputs.
2. **No Self-Verification:** The implementing agent (`implementer_id`) can never mark its own task `VERIFIED` or `COMPLETED`.
3. **Hard Human Gates (`REQ-AGT-001`, `D19`):** AI agents may **never** execute legacy Steps `5/7/8`, canonical Steps `6/8/9`, or resume `NEEDS_HUMAN_APPROVAL`. Only a licensed/authorized human role may approve.
4. **Strict Tenant Isolation & Ethical Walls (`REQ-AUTH-001`, `NFR-SEC-001`):** Filter every query/mutation by `tenant_id` and enforce `ethical_walls`.
5. **Append-Only Auditability (`REQ-AUD-001`, `NFR-AUD-001`):** Never allow `UPDATE`/`DELETE` on `audit_logs`; maintain SHA-256 hash chaining.
6. **Bi-Temporal Legal Accuracy:**
   - `D02`: `IPC/CrPC/IEA` (< `2024-07-01`) vs `BNS/BNSS/BSA` (≥ `2024-07-01`)
   - `D07`: `Income-tax Act, 1961 (PY/AY)` (< `2026-04-01`) vs `Income-tax Act, 2025 (Unified Tax Year)` (≥ `2026-04-01`)
   - `D14`: `4 Labour Codes` effective `2025-11-21`, Central Rules `2026-05-08`; **always verify State Rules separately**
   - `D18`: `DPDP Rules, 2025 (G.S.R. 846(E))` phased (`2025-11-13` → `2026-11-13` → `2027-05-13` + 72h breach SLA)
   - `D20`: Exclude `PROPOSED` bills from default compliance queries
7. **Policy & Budget Guardrails:** Enforce `PolicyEngine` (secret redaction, path guard, unsafe shell block, prompt-injection sanitization, anti-test-weakening) and `ExecutionBudget` caps.

## Requirement Routing Map (All 20 `REQ-*`)
- **Foundation & Security (`P0`):** `REQ-AUTH-001`, `REQ-CORE-001`, `REQ-AUD-001`, `REQ-DPDP-001`, `REQ-AGT-001` → `application/backend/rbac_gates.py`, `db.py`, `services.py`, `core/policy_engine.py`
- **Bi-Temporal Knowledge (`P0`):** `REQ-RAG-001` → `application/backend/legal_regime.py`, `services.py` (`grounded_legal_search`)
- **Litigation & Tax Core (`P0`):** `REQ-ADV-001`, `REQ-GST-001`, `REQ-TAX-001`, `REQ-ROC-001` → `services.py`, `server.py`, `application/frontend/index.html`
- **Operational Breadth (`P1`):** `REQ-CA-001`, `REQ-CS-001`, `REQ-LAB-001`, `REQ-LIC-001`, `REQ-BNK-001`, `REQ-TND-001`, `REQ-BILL-001` → `services.py`, `server.py`, `application/frontend/index.html`
- **Specialist Expansion (`P2`):** `REQ-CMA-001`, `REQ-IBC-001`, `REQ-IP-001` → `services.py`, `server.py`, `application/frontend/index.html`

## Automated Verification Commands
```powershell
python skills/bharat-legalos-autonomous-builder/scripts/audit_skill_coverage.py
python -m unittest discover -s skills/bharat-legalos-autonomous-builder/tests -p "test_*.py"
```
(In monorepo mode, also run `POST /api/harness/run-checks` across all 18 allowlisted suites.)
