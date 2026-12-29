# Bharat LegalOS — Harness Execution Runbook (V4.3)

## 1. Setup
- Antigravity: register the skill in workspace discovery or clone into `.agents/skills/bharat-legalos-autonomous-builder/`.
- Claude Code: copy/symlink into `.claude/skills/bharat-legalos-autonomous-builder/`.
- OpenCode: reference `SKILL.md` from `AGENTS.md` or the supported skills directory.
- Core harness: Python standard library. Optional production integrations are supplied by the host.

## 2. Execution and state
The orchestrator uses a single-writer atomic JSON state file. Atomic replacement protects against partial writes, but does not provide multi-process locking. Run one writer per run. For concurrent workers or replicas, move state and operation journal to a transactional database with leases, fencing tokens, compare-and-swap transitions, unique idempotency keys and a durable outbox.

Before every external side effect, persist an operation-journal entry with status `STARTED`. Record `SUCCEEDED` or `FAILED` after the call. If the process crashes after an operation starts, the outcome is ambiguous: recovery must block and require reconciliation. Never blindly replay an uncertain side effect.

## 3. Human approval and verification
Only `is_human=True` actors with roles `ADVOCATE`, `CA`, `CS`, `CMA`, or `AUTHORIZED_SIGNATORY` can exit `NEEDS_HUMAN_APPROVAL`, and only to `READY`. The harness role allowlist is not proof of professional credentials. The host application must derive actor identity and role from a trusted identity provider and enforce matter-specific authority.

A task can enter `VERIFIED` only when tests explicitly report `all_passed: true`, review evidence explicitly reports `approved: true`, reviewer role is `INDEPENDENT_REVIEWER`, `QA_REVIEWER`, or `SECURITY_REVIEWER`, and reviewer identity differs from implementer.

## 4. MCP integration
Use `core/mcp_sdk_adapter.py` to bridge an official MCP Python SDK client into `DynamicMCPRouter`. The host supplies `client_factory(endpoint, token_provider)`, which returns an async context manager implementing `list_tools()` and `call_tool(name, arguments)`. The adapter keeps the client session open until `close()`.

The host is responsible for OAuth discovery and refresh, token storage, tenant-scoped credentials, TLS verification, server allowlisting and authorization. Never pass user-controlled endpoints directly into the adapter. Keep credentials out of logs and agent prompts. The legacy `core/mcp_client.py` is a minimal compatibility client, not the preferred production transport.

The router validates tool input schemas fail-closed for supported JSON Schema keywords. Unsupported composition and reference keywords are rejected. Timeouts are ambiguous and are not automatically retried. Automatic retries are limited to connection/OS errors for tools marked both read-only and idempotent. Fallbacks must be semantically equivalent read-only operations and independently pass schema validation.

## 5. Agent execution isolation
- `MultiAgentRuntime` schedules a DAG and enforces declared capability allowlists, but its threads are not isolated.
- `SubprocessAgentExecutor` adds process separation, fixed allowlisted executable, no shell, scrubbed environment, timeout and output caps. It is not a sandbox and inherits OS-level access available to its user.
- For untrusted code, use `ContainerAgentExecutor` with a host-managed OCI runner. The runner must enforce digest-pinned images, no network, read-only root filesystem, non-root UID, dropped capabilities, no-new-privileges, non-privileged execution, and CPU/memory/PID/time/output limits. Fail closed if any control is unavailable.
- Never mount the Docker socket, host home, credentials directory or the full repository writable. Mount only task-scoped inputs/outputs. Verify actual runtime configuration in integration tests.

## 6. Evidence storage and encryption
`EvidenceManager(database=...)` uses SQLite persistence and survives process restarts. It is durable, but is not encrypted at rest by this module. Do not store sensitive client/matter data until deployment has verified SQLCipher with KMS-managed keys or managed encrypted database/storage with encrypted backups, access controls, key rotation and restore testing. Do not implement custom cryptography or store raw keys beside databases.

## 7. LegalOS production gates
Before real legal matter data or external filing:
- tenant isolation and matter-level ethical walls tested with adversarial cross-tenant tests;
- PII/privilege classification, retention, deletion and data residency approved;
- identity provider verifies advocate/authorized signatory identity and matter authority;
- audit events are append-only, tamper-evident and independently exportable;
- legal evidence includes source, retrieval timestamp, jurisdiction, effective date and supersession history;
- human approval is required for filings, payments, notices and irreversible external actions;
- backup restore, incident response, secret rotation and vulnerability scanning tested.

## 8. Verification commands
```powershell
python -m unittest discover -s tests -p "test_*.py" -v
python scripts/audit_skill_coverage.py
```
Run monorepo application checks separately when the LegalOS application workspace is available. CI success proves only the tested repository behavior, not production security or legal correctness.
