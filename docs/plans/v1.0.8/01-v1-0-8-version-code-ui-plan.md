---
project: ctfd-dabadaba-scrawl
version: "1.0.8"
internal_code: "1000800"
kind: plan
status: completed
date: "2026-12-13"
agent: "original author unrecorded"
---

# v1.0.8 Plan — UI 7-Digit Internal Version Code Parity

- Target: `1.0.8` (`1000800`)
- Status: `completed`
- Date: `2026-12-13`

1. Display `v{__version__} ({__version_code__})` in `MainWindow` `VersionPill` and `FirstRunDialog` title.
2. Add headless PySide6 assertion in `tests/test_gui_headless.py`.
3. Synchronize workflow adapter, bump manifests to `1.0.8` (`1000800`), and verify all linters, tests, and governance checks.
