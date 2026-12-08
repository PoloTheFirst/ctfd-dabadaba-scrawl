# Antigravity Workspace Rule Adapter (.agent/rules/atelier-standards.md)

<!-- ATELIER-COCKPIT:BEGIN adapter=antigravity-workspace hash=520593908e65fcd9d1706a4b2f724fba32971b9eaa53ae6a4f406807ed39ebb5 -->
- **Layer 1 SSOT:** `~/.local/share/atelier-cockpit/governance/UNIVERSAL_AGENT_RULES.md` (`sha256=520593908e65fcd9d1706a4b2f724fba32971b9eaa53ae6a4f406807ed39ebb5`).
- **Rule Budget:** Keep this rule file strictly `< 12,000` characters; load `governance/reference/` only on demand.
- **Alarm Gate:** Halt immediately if `model_mismatch_alarm.severity == "CRITICAL_ALARM"` and `override_confirmed != true`.
- **Workflows:** Use `.agent/workflows/atelier-plan.md`, `atelier-audit.md`, and `atelier-release.md`.
- **Deterministic Check:** Run `atelierctl governance audit --repo .` (`exit 0`) before reporting completion.
<!-- ATELIER-COCKPIT:END -->

## Workspace Delta (User-Authored — Preserved by Sync)

- **Repository:** `ctfd-dabadaba-scrawl` (Public MIT Desktop App)
- **Verify Commands:** `uv run --locked ruff check . && QT_QPA_PLATFORM=offscreen uv run --locked pytest -v && python3 tools/version_code.py --check && python3 tools/docs/manage.py check`
- **Write Scope:** `~/Projects/ctfd-dabadaba-scrawl` only; zero private paths, tokens, or solve/like/rating fields in generated archives.
