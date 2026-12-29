---
trigger: always_on
---

# Antigravity Workspace Rule Adapter (.agent/rules/atelier-standards.md)

<!-- ATELIER-COCKPIT:BEGIN adapter=antigravity-workspace hash=9c2a6797dcbb6c3e883f3e384c0dfe0be58e6a50245e320f756f2c4f5666c097 -->
1. Before editing, run `atelierctl governance check-alarm`. Halt on `CRITICAL_ALARM` unless `override_confirmed: true`.
2. Run `atelierctl lint --repo .` and `atelierctl governance audit --repo .`. Resolve every failing rule and verify both exit 0.
3. Run project tests, record verified status with `atelierctl project sync` and obtain explicit approval before publishing or syncing external repositories.
4. For schema v2 releases, run `atelierctl fleet verify --repo . --json`. Resolve failing or missing release evidence, including README, changelog and docs_synced_version. Keep unverified forward targets open until GitHub Latest, commit, notes and downloads agree.
5. Atelier Universe apps use Material 3 Expressive and a dedicated symbolic Atelier icon per repository. Ehekatl keeps its own lore-based artwork. Respect archival, upstream and system configuration boundaries.
6. Record source review, target tests and delivery separately for each component, edition and platform. A design declaration or build file proves only metadata. For release acceptance require current target results, accessible light and dark UI evidence where applicable, tested error recovery, versioned boundaries, health, redaction and rollback. Use `atelierctl fleet verify --repo . --level tested --json` with the updated verifier and verify actual delivery separately. Keep missing, blocked, failed or stale results open.
7. When the owner completes a stable version or moves to a patch, inspect `atelierctl release list` before advancing. If no decision exists, pin the current commit and notes with `atelierctl release review --project ID --tag TAG --event complete` or `--event next-patch` on the updated daemon. Preserve existing decisions. Review original notes and download hashes before selecting a channel. Never publish without explicit authorization for that target. After approval verify the actual GitHub Latest pointer, peeled tag, title, notes and downloads. Never demote a newer stable.
8. Every Atelier project, public or private, must use `v1.0.0` for its first software release (source version `1.0.0`, build code `1000000`). Keep earlier work local and unreleased. Never publish a preview first. Verify release history before tagging or publishing. Preserve existing published history and continue its version sequence.
<!-- ATELIER-COCKPIT:END -->

## Workspace Delta (User-Authored — Preserved by Sync)

- **Repository:** `ctfd-dabadaba-scrawl` (Public MIT Desktop App)
- **Verify Commands:** `uv run --locked ruff check . && QT_QPA_PLATFORM=offscreen uv run --locked pytest -v && python3 tools/version_code.py --check && python3 tools/docs/manage.py check`
- **Write Scope:** `~/Projects/ctfd-dabadaba-scrawl` only; zero private paths, tokens, or solve/like/rating fields in generated archives.
