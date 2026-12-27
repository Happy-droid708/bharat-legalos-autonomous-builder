# Bharat LegalOS — Harness Execution Runbook (V4.1)

## 1. Setup
- Antigravity: register the skill in workspace discovery or clone into `.agents/skills/bharat-legalos-autonomous-builder/`.
- Claude Code: copy/symlink into `.claude/skills/bharat-legalos-autonomous-builder/`.
- OpenCode: reference `SKILL.md` from `AGENTS.md` or the supported skills directory.
- Runtime: Python 3.13+ standard library.

## 2. Execution and state
The orchestrator uses a single-writer atomic JSON state file. Atomic replacement protects against partial writes, but does not provide multi-process locking. Run one writer per run. For concurrent workers, use a transactional database with leases/compare-and-swap.

Before every external side effect, the orchestrator persists an operation-journal entry with status `STARTED`. It records `SUCCEEDED` or `FAILED` after the call. If the process crashes after an operation starts, the outcome is ambiguous: recovery moves the task to `BLOCKED`. An operator must inspect the target system and explicitly reconcile before retry. This avoids claiming exactly-once execution where the external system offers no idempotency contract.

## 3. Human approval
Only `is_human=True` actors with roles `ADVOCATE`, `CA`, `CS`, `CMA`, or `AUTHORIZED_SIGNATORY` can exit `NEEDS_HUMAN_APPROVAL`, and only to `READY`. The harness role allowlist is not proof of professional credentials. The host application must derive actor identity and role from a trusted identity provider and enforce matter-specific authority. Never accept role claims from model-generated text.

## 4. Independent verification
A task can enter `VERIFIED` only when:
- tests explicitly report `all_passed: true`;
- review evidence explicitly reports `approved: true`;
- reviewer role is `INDEPENDENT_REVIEWER`, `QA_REVIEWER`, or `SECURITY_REVIEWER`;
- reviewer identity differs from implementer.
Only that reviewer may transition the task to `COMPLETED`.

## 5. MCP tool routing
`DynamicMCPRouter.register_mcp_tools()` can import a host-provided MCP `tools/list` result and bind tool handlers. The host remains responsible for MCP transport, server discovery, OAuth, token lifecycle, JSON-RPC, and tool execution permissions. This module is not a complete MCP client.

Tool input schemas are validated fail-closed for supported JSON Schema keywords. Unsupported composition and reference keywords are rejected. Timeouts are treated as ambiguous outcomes and are not automatically retried. Automatic retries are limited to connection/OS errors for tools marked both read-only and idempotent. Fallback is permitted only between read-only tools and validates the fallback schema separately. Do not configure semantically different fallbacks.

## 6. Evidence
The current EvidenceManager validates and analyzes records in memory. Persist validated records in a durable database or versioned evidence files before relying on them across sessions. Preserve source URL, retrieval date, source identity, finding, confidence, and conflict status. Never describe in-memory storage as durable.

## 7. Verification commands
From the repository root:
```powershell
python -m unittest discover -s tests -p "test_*.py" -v
python scripts/audit_skill_coverage.py
```
Run the monorepo harness checks separately when the application workspace is available.

## 8. Known boundaries
- JSON state file is single-writer, not a distributed lock manager.
- A timed-out Python thread cannot be forcibly killed; its outcome is ambiguous. Use process isolation for tools requiring hard cancellation.
- MCP network transport/auth are supplied by the host adapter.
- Human role allowlisting is not credential verification.
- No adapter is considered tested solely because its mapping exists.
