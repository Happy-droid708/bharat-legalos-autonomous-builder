# Bharat LegalOS — Local Edition

A local-first harness skill and workspace bootstrapper. It runs inside Claude Code, OpenCode, Antigravity, or another coding harness using that harness's existing terminal, filesystem, browser, MCP, and agent capabilities.

## Non-negotiable architecture

- This is a skill/instruction package, **not a hosted application or service**.
- No VPS, server, daemon, Docker, Supabase, Next.js backend, hosted database, or custom MCP server is required.
- Research and external sources may require internet access. Authenticated sites and paid APIs may require credentials supplied by the user.
- All project artifacts, checkpoints, source captures, evidence records, and indexes are written to the local workspace.
- Harness capabilities differ. Discover what is actually available; never claim a browser/MCP/agent action happened if it did not.
- No legal filing, client communication, payment, notice dispatch, or other irreversible external action without explicit human approval.

## Quick start (Windows PowerShell)

```powershell
cd path\to\bharat-legalos-autonomous-builder
python .\bharat-legalos-local\scripts\bootstrap_workspace.py --workspace .\.bharat-legalos
python .\bharat-legalos-local\scripts\doctor.py --workspace .\.bharat-legalos
```

macOS/Linux:

```bash
python3 bharat-legalos-local/scripts/bootstrap_workspace.py --workspace ./.bharat-legalos
python3 bharat-legalos-local/scripts/doctor.py --workspace ./.bharat-legalos
```

Then open the repository/workspace in your harness and load `bharat-legalos-local/SKILL.md` as the operating instructions. Point the skill at the created `.bharat-legalos/` directory.

## Local workspace layout

```
.bharat-legalos/
  00-governance/       approvals, scope, policies
  01-research/         research plans and notes
  02-sources/          source metadata and permitted captures
  03-evidence/         evidence records and validation
  04-knowledge-base/   curated Markdown knowledge
  05-rag/              local indexes (optional)
  06-requirements/     validated requirements
  07-architecture/     architecture and decisions
  08-implementation/   code and implementation notes
  09-tests/            test plans and results
  10-reviews/          independent reviews
  11-reports/          deliverables and status reports
  12-archive/          superseded artifacts
  state/               local checkpoints and run journal
```

## Runtime behavior

The harness should use native tools first. If native subagents are unavailable, execute role-based work sequentially. If MCP tools are absent, continue with available browser/search/terminal tools and record the limitation. Do not install services just to satisfy an optional integration.

SQLite is optional and local; the workspace can operate with Markdown/JSON alone. SQLite files are not encrypted at rest by default. Keep confidential client data out of the workspace unless the device and storage are appropriately protected.

## Execution loop

Discover → Plan → Research → Collect sources → Validate evidence → Build knowledge base → Requirements → Architecture → Implement → Test → Independent review → Package → Report.

Persist a checkpoint after every phase. Resume from the last verified checkpoint after interruption. If an external side effect has ambiguous status, stop and ask a human rather than replaying it.

## Safety and legal-quality boundaries

This is an engineering/research harness, not a substitute for an advocate's judgment. Preserve jurisdiction, court, date, source authority, and uncertainty. Distinguish statutes, rules, judgments, commentary, and secondary sources. Never fabricate citations or represent unverified content as law. A human advocate must review legal outputs before client use or filing.

## Tests

```powershell
python -m unittest discover -s bharat-legalos-local/tests -v
```

See [RUNBOOK.md](RUNBOOK.md) for operation and recovery details.
