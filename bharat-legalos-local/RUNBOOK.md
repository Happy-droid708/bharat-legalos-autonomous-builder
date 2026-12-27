# Local Edition Runbook

## Setup
1. Open the repository in the chosen harness.
2. Run the workspace bootstrap script from the repository root.
3. Run the doctor script and inspect the capability report.
4. Load `SKILL.md` into the harness session.
5. Confirm the workspace path and task scope.

## Windows PowerShell
```powershell
python .\bharat-legalos-local\scripts\bootstrap_workspace.py --workspace .\.bharat-legalos
python .\bharat-legalos-local\scripts\doctor.py --workspace .\.bharat-legalos
python -m unittest discover -s .\bharat-legalos-local\tests -v
```

## macOS/Linux
```bash
python3 bharat-legalos-local/scripts/bootstrap_workspace.py --workspace ./.bharat-legalos
python3 bharat-legalos-local/scripts/doctor.py --workspace ./.bharat-legalos
python3 -m unittest discover -s bharat-legalos-local/tests -v
```

## Workspace configuration
Pass `--workspace PATH` to both scripts. Relative paths resolve from the current working directory. Scripts create only the requested workspace and do not delete or overwrite existing files. Bootstrap is idempotent.

## Recovery
- Read `state/run.json` and the end of `state/journal.jsonl`.
- Verify all artifacts listed by the last checkpoint.
- Resume only from the last verified phase.
- If an external action (email, filing, payment, API mutation) may or may not have happened, do not repeat it. Ask the user to verify.

## Data protection
- Workspace files are stored in plaintext unless the host filesystem provides encryption.
- Apply OS account protections and full-disk encryption for sensitive work.
- Do not place secrets in Markdown, JSON, logs, Git, or evidence metadata.
- Do not commit client/case files to a public repository.
- Respect source copyright and access terms; store metadata and permitted excerpts only.

## Troubleshooting
- Python is optional for the harness skill itself; scripts require Python 3.9+.
- SQLite is optional. If unavailable, use Markdown/JSON.
- Browser/MCP/subagents are harness-dependent. The skill must report unavailable capabilities and use fallbacks rather than installing hosted infrastructure.
- If a permission boundary blocks writes, request approval for the exact path/action.
