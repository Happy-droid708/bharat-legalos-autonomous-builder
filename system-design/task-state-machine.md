# Formal Task Execution State Machine (V4.0)

- **Machine-Readable Spec:** `system-design/task-state-machine.json`
- **Enforcement Module:** `core/state_machine.py`

## Lifecycle Flow
`DISCOVERED → RESEARCHING → RESEARCH_VALIDATED → PLANNED → READY → IMPLEMENTING → TESTING → REVIEWING → VERIFIED → COMPLETED`

## Exception & Gate States
- `NEEDS_RESEARCH`: Missing, stale, or conflicting evidence; routes back to `RESEARCHING`.
- `NEEDS_HUMAN_APPROVAL`: Mandatory LegalOS gate (legacy Steps `5/7/8`, canonical Steps `6/8/9`) or destructive action; only a human actor (`is_human=True`, non-`AI_AGENT`) may resume it.
- `RETRY_PENDING`: Recoverable failure (e.g., transient tool error) up to `max_retries` (default `3`); exceeding budget transitions to `FAILED` (dead-letter).
- `BLOCKED`: External blocker (missing MCP auth, CAPTCHA, missing dependency).
- `FAILED` / `CANCELLED`: Terminal/dead-letter states.

## Non-Bypassable Invariants
1. **No Self-Verification:** `REVIEWING → VERIFIED` fails if `reviewer_id == implementer_id`.
2. **Evidence Gates:** `TESTING → REVIEWING` requires non-empty `test_results` with `all_passed=True`; `VERIFIED → COMPLETED` requires `independent_review_pass`.
3. **Idempotency:** Already `VERIFIED` or `COMPLETED` tasks are skipped on resume.
