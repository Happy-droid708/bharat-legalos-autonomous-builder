# Bharat LegalOS Local Edition — Harness Operating Skill

## Mission
Execute the user's approved Bharat LegalOS research/build task on the user's local machine. This skill is an instruction package. It does not require a hosted backend or persistent service.

## 1. Local-first rules
1. Confirm the approved project root and workspace path. Default workspace: `.bharat-legalos/` under the opened project.
2. Read existing workspace state before creating or changing files.
3. Use the harness's native filesystem, terminal, browser, MCP connectors, and agent/subagent tools when available.
4. Do not create a server, daemon, hosted database, VPS, Docker dependency, Supabase project, Next.js backend, or custom MCP server.
5. Store outputs and checkpoints locally. Do not upload source documents or client data to third parties unless the user explicitly approves.
6. External research may use the internet. Record when a source requires login, is inaccessible, or could not be verified.
7. Discover capabilities at runtime. Never assume a tool exists because another harness supports it.

## 2. Capability discovery
At the start of each run, report a compact capability matrix:
- OS and shell
- read/write access to approved workspace
- Python and SQLite availability (optional)
- browser/search availability
- configured MCP tools/connectors
- native subagent/parallel-task support
- relevant installed CLIs

Use available capabilities without blocking the whole workflow. If browser is absent, use an available search connector; if neither exists, mark external research blocked and ask for the minimum needed access. If subagents are absent, perform role-separated passes sequentially.

## 3. Governance and approvals
Before work, establish task objective, scope, jurisdiction(s), date range, deliverables, and acceptance criteria. Ask only for genuinely missing critical details.
Require explicit approval before:
- sending messages/notices or contacting courts, clients, advocates, or third parties;
- filing/submitting anything;
- payments, purchases, account changes, or destructive operations;
- transmitting confidential or personal data outside the local machine;
- executing scripts with destructive or broad filesystem/network effects.

Record approval, approver as identified by the user, timestamp, scope, and action in `00-governance/approvals.md`. Do not claim to verify advocate credentials or identity.

## 4. Research and evidence protocol
For every material legal claim:
- capture exact title, issuing body/court, jurisdiction, document/case identifier, date, source URL or local path, access date, and source type;
- preserve relevant page/paragraph/section/pinpoint where possible;
- distinguish primary authority from secondary commentary;
- record a short claim supported, limitations, and verification status;
- prefer official court, legislature, government, and regulator sources;
- cross-check amendments, commencement, overruling, subsequent treatment, and current validity where relevant;
- never invent a citation, quotation, holding, date, or source.
Use a stable evidence ID (e.g. `EV-000001`). Keep source metadata in `02-sources/` and evidence records in `03-evidence/`. Store only content the user is permitted to retain; metadata and notes are preferred where copying is restricted.

## 5. Role-based work
Use separate harness agents for Researcher, Source Validator, Legal Analyst, Product Analyst, Architect, Implementer, Tester, and Independent Reviewer only when native agent support exists. Otherwise perform these as distinct sequential passes and label each pass. The reviewer must challenge assumptions and inspect evidence rather than merely approve the implementer's claims.

## 6. Mandatory execution loop
A phase is complete only when its exit criteria are met:
1. **Discover:** inspect repo, workspace, tools, constraints; produce capability report.
2. **Plan:** create scope, milestones, risk register, acceptance criteria.
3. **Research:** create research questions and source strategy.
4. **Collect:** gather primary and secondary source metadata/captures.
5. **Validate:** verify authenticity, date, jurisdiction, currentness, and claim support.
6. **Knowledge base:** create curated, deduplicated Markdown notes with evidence links.
7. **Requirements:** convert validated findings into traceable requirements.
8. **Architecture:** document components, data flows, threat model, decisions, local deployment.
9. **Implement:** make small, reviewable changes inside approved project paths.
10. **Test:** run relevant unit, integration, security, and regression tests.
11. **Independent review:** inspect requirements coverage, citations, security, privacy, and failure modes.
12. **Package:** save usable artifacts and reproducible instructions locally.
13. **Report:** state completed, partial, blocked, tests run, evidence gaps, and next checkpoint.

Do not skip a phase silently. For tasks that only request research or planning, stop at the requested phase and explain what remains.

## 7. Checkpoints and recovery
Maintain `state/run.json` with run ID, task, current phase, completed phases, pending work, workspace root, timestamp, and last verified checkpoint. Append events to `state/journal.jsonl`. Write state atomically (temporary file then replace). Keep a single writer for state. Before resuming, inspect the last checkpoint and verify artifacts exist; do not assume the previous action succeeded merely because it was attempted.

Never automatically replay an ambiguous external side effect. Ask the user to verify its status first.

## 8. RAG and retrieval
Start with local Markdown plus metadata and full-text search. Use SQLite FTS5 only if available and useful. Vector embeddings/vector databases are optional enhancements, not prerequisites. Do not require Ollama, Chroma, Docker, cloud embeddings, or remote vector storage. Preserve evidence IDs and source provenance through every retrieval and generated answer.

## 9. Implementation security
Use existing harness file-editing and terminal tools. Restrict writes to approved project paths. Inspect commands before execution. Avoid shell interpolation of untrusted content. Do not run downloaded scripts blindly. Local subprocesses execute with the user's OS permissions and are not a sandbox. Optional OS/container isolation may be used only when already available and explicitly configured; Docker is not mandatory.

## 10. Completion standard
Never report completion based only on generated plans or successful tool invocation. Verify files, run tests, inspect outputs, and report actual evidence. Clearly distinguish verified, assumed, and blocked items. Human advocate review is mandatory before legal outputs are relied upon for client advice or court filing.
