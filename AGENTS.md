# CTFd Dabadaba Scrawl — Repository Delta Adapter (AGENTS.md)

<!-- ATELIER-COCKPIT:BEGIN adapter=codex-repo hash=520593908e65fcd9d1706a4b2f724fba32971b9eaa53ae6a4f406807ed39ebb5 -->
- **Governance SSOT:** Follow `~/.local/share/atelier-cockpit/governance/UNIVERSAL_AGENT_RULES.md` (`sha256=520593908e65fcd9d1706a4b2f724fba32971b9eaa53ae6a4f406807ed39ebb5`). Do not duplicate universal rules or create per-model rulebooks.
- **Pre-Flight Alarm:** Halt before editing if a Handoff Contract or `atelierctl governance check-alarm` reports `CRITICAL_ALARM` without `override_confirmed: true`.
- **Prompts & Packaging:** Move loose prompts from the workspace root (`~/Projects/`) or `_archive/` into `docs/prompts/vX.Y.Z/` + `INDEX.md` (`local/` if raw in public repo) and flip `status` on closeout; follow `package-management` for Linux/Windows releases.
- **Budget & Audit:** Keep combined Codex `AGENTS.md` chain `< 32 KiB`; verify `atelierctl governance audit --repo .` (`exit 0`) and `atelier-daemon scan-secrets --all`.
<!-- ATELIER-COCKPIT:END -->

## Project Delta

- **Stack:** Python 3 (`>=3.11`), `PySide6-Essentials` (Qt 6 Widgets), `httpx`, stdlib `tarfile`/`gzip`, optional `keyring`, managed by `uv` (`uv.lock`).
- **Write Scope:** Repository root only (`~/Projects/ctfd-dabadaba-scrawl`). Public MIT repository — never commit workstation home paths, private URLs, or API tokens.
- **Negative Constraints:** Generated CTFd `README.md` archives MUST omit likes, upvotes/downvotes, ratings, and solve counts (`solves`). Never log or persist CTFd API keys to disk.

## Build & Verify

```sh
uv run --locked ruff check .
QT_QPA_PLATFORM=offscreen uv run --locked pytest -v
python3 tools/version_code.py --check
python3 tools/docs/manage.py check
atelierctl governance audit --repo .
atelierctl blueprint audit --repo .
atelier-daemon scan-secrets --all
```

After updating documentation sources, run `python3 tools/docs/manage.py refresh && python3 tools/docs/manage.py check`.

## Atelier Cockpit project status

At creation, milestone, release, or handoff, run `atelierctl project sync --repo "$PWD" --status 'Short verified status'`. If the CLI is unavailable, commit one factual line to `docs/ATELIER_STATUS.md`.
