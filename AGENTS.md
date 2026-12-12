# CTFd Dabadaba Scrawl — Repository Delta Adapter (AGENTS.md)

<!-- ATELIER-COCKPIT:BEGIN adapter=codex-repo hash=4bcf7d487fca091096db0626210745c11acecfc08dbf0d20c5d85e42dadfb797 -->
1. Before editing, run `atelierctl governance check-alarm`. Halt on `CRITICAL_ALARM` unless `override_confirmed: true`.
2. Run `atelierctl lint --repo .` and `atelierctl governance audit --repo .`. Resolve every failing rule and verify both exit 0.
3. Run project tests, record verified status with `atelierctl project sync` and obtain explicit approval before publishing or syncing external repositories.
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
