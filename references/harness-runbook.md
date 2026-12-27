# Bharat LegalOS — Harness Execution Runbook (V4.0)

## 1. Installation & Setup
- **Antigravity:** Register `../skills` in `.agents/skills.json` (workspace discovery) or clone into `.agents/skills/bharat-legalos-autonomous-builder/`.
- **Claude Code:** Copy or symlink into `.claude/skills/bharat-legalos-autonomous-builder/`.
- **OpenCode:** Reference `skills/bharat-legalos-autonomous-builder/SKILL.md` in `AGENTS.md` or `.opencode/skills/`.
- **Runtime:** Python 3.13+ stdlib only (no `pip` packages required).

## 2. Cross-Harness Execution (`Antigravity`, `Claude Code`, `OpenCode`)
Use `core/adapter_resolver.py` + `adapters/capabilities.json` to map abstract capabilities (`read_file`, `write_file`, `run_shell`, `browser`, `web_search`, `mcp_call`) to the host harness. Only Antigravity is `TESTED_IN_SESSION`; Claude Code and OpenCode are `UNTESTED_IN_THIS_SESSION`.

## 3. Research & Evidence Workflow
1. Search authoritative primary sources (official docs, gazettes, specs).
2. Store structured records via `core/evidence_manager.py` (`research_id`, `topic`, `source_name`, `source_url`, `retrieval_date`, `key_finding`, `confidence`).
3. Run `detect_conflicts()` and `find_stale_records()` before transitioning a task to `RESEARCH_VALIDATED`.

## 4. Multi-Agent & Autonomous Loop (`core/orchestrator.py`)
1. `PersistentStateManager` loads existing `run_state.json` or initializes a new run.
2. `RecoveryManager` reconciles interrupted tasks (`IMPLEMENTING`/`TESTING`/`REVIEWING` → `READY`; `VERIFIED`/`COMPLETED` skipped).
3. `select_next_ready_task()` validates the DAG (`validate_dependency_dag`) and picks the highest-priority (`P0 > P1 > P2`) unblocked task.
4. `TaskStateMachine` enforces `READY → IMPLEMENTING → TESTING → REVIEWING → VERIFIED → COMPLETED`, requiring `reviewer_id != implementer_id` and passing `test_results`.
5. `ExecutionBudget` caps `max_iterations`, `max_time_seconds`, and `max_tool_calls`.

## 5. MCP Configuration & Fallbacks (`core/mcp_router.py`)
Register tools with `ToolSpec(name, required_params, auth_required, authenticated, fallback_tool, handler)`. Unauthenticated or failing tools automatically route to `fallback_tool` when configured.

## 6. Security & Human Gates (`core/policy_engine.py`)
- Enforce `tenant_id` isolation, workspace path boundaries, secret redaction, unsafe shell blocking, prompt-injection sanitization, and anti-test-weakening.
- Only human actors (`is_human=True`, non-`AI_AGENT`) may resume `NEEDS_HUMAN_APPROVAL`.

## 7. Testing & Verification
```powershell
python skills/bharat-legalos-autonomous-builder/scripts/audit_skill_coverage.py
python -m unittest discover -s skills/bharat-legalos-autonomous-builder/tests -p "test_*.py"
```

## 8. Troubleshooting, Extending & V3.0 → V4.0 Migration
- **Troubleshooting:** Check `run_state.json` for `BLOCKED` or `FAILED` (dead-letter) tasks and `tool_logs` for auth/timeout errors.
- **Extending:** Add new roles to `system-design/agent-registry.json` and new tools via `DynamicMCPRouter.register()`.
- **V3.0 → V4.0 Migration:** V3.0 prose rules are preserved; V4.0 adds `core/` runtime modules, `task-state-machine.json`, `capabilities.json`, and standalone `tests/`.
