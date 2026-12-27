# Bharat LegalOS Autonomous Builder — V4.0 Architecture

## 1. Design Principles
- **Zero External Runtime Dependencies:** Built on Python 3.13 stdlib so it runs identically in Antigravity, Claude Code, OpenCode, and standalone CI without `pip` bloat.
- **Deterministic Control Outside Prompts:** State transitions, dependency resolution, retry budgets, policy guardrails, and human gates are enforced by Python modules in `core/`, not left to LLM memory.
- **Independent Verification:** The implementing agent can never mark its own task `VERIFIED` or `COMPLETED`; an independent reviewer agent must validate acceptance criteria and test evidence.
- **LegalOS Safety First:** Preserves tenant isolation, matter ethical walls, append-only auditability, bi-temporal statutory dates, and non-bypassable human approval gates.

## 2. Modular Component Map

| Component | Module | Responsibilities |
|---|---|---|
| **Master Orchestrator** | `core/orchestrator.py` | Loads project state, runs autonomous loop with iteration/time/tool budgets, dispatches highest-priority ready tasks, invokes independent review, generates release report. |
| **Evidence Manager** | `core/evidence_manager.py` | Stores/validates research evidence, enforces required citation fields, detects duplicates/conflicts, checks freshness (`max_age_days`). |
| **Planning Engine** | `core/planner.py` | Converts requirements into tasks with dependency DAG, cycle detection, priority ordering (`P0 > P1 > P2`), complexity, and acceptance criteria. |
| **State Machine & Task Engine** | `core/state_machine.py` | Enforces `task-state-machine.json` transitions, evidence requirements, retry limits, and independent reviewer separation. |
| **Persistent State Manager** | `core/state_manager.py` | Atomic JSON state & checkpoint persistence (`deployment/checkpoints/`), decision history, tool execution logs, and session continuation. |
| **Recovery Manager** | `core/recovery.py` | Detects interrupted runs, restores last checkpoint, avoids re-running `VERIFIED`/`COMPLETED` tasks, moves exhausted retries to `FAILED`/`BLOCKED`, escalates unrecoverable errors. |
| **Dynamic MCP Router** | `core/mcp_router.py` | Registers/discovers tools, validates parameters against schemas, checks auth before invocation, handles timeouts/retries/fallbacks, sanitizes untrusted outputs. |
| **Policy & Human Approval Manager** | `core/policy_engine.py` | Enforces tenant isolation, secret redaction, path traversal guard, anti-test-weakening guard, prompt-injection sanitization, and explicit human-approval transitions. |
| **Capability Abstraction Layer** | `core/adapter_resolver.py` | Resolves abstract capabilities (`read_file`, `write_file`, `run_shell`, `browser`, `mcp_call`) to Antigravity, Claude Code, or OpenCode tools with truthful verification status. |
