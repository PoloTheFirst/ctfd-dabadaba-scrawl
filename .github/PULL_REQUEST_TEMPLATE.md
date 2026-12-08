## Summary

<!-- Briefly describe what changed and why. -->

## Verification Checklist

- [ ] `uv run --locked ruff check .` passes
- [ ] `QT_QPA_PLATFORM=offscreen uv run --locked pytest -v` passes (including bijective round-trip, negative-constraint `README.md`, mock CTFd E2E, and `1280x800` layout tests)
- [ ] `python3 tools/version_code.py --check` passes (`vM.m.p` <-> `M mm pp dd`)
- [ ] `python3 tools/docs/manage.py check` passes
- [ ] No real tokens, credentials, private URLs, or workstation paths are included
- [ ] `CHANGELOG.md` updated if releasing a new version
