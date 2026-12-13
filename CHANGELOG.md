## v1.0.8 (2026-12-13)

# Display 7-Digit Internal Version Code in Desktop UI

CTFd Dabadaba Scrawl `v1.0.8` (`1000800`) aligns the desktop header version pill and first-run dialog title with the ecosystem 7-digit internal version-code display standard.

### Added

- Added headless PySide6 regression assertion confirming `MainWindow.version_pill` renders `v1.0.8 (1000800)`.

### Changed

- Updated `MainWindow` header `VersionPill` and `FirstRunDialog` title to display both semver and the 7-digit internal version code (`v1.0.8 (1000800)`).
- Synchronized the release workflow adapter and bumped Linux/Windows packaging manifests to `1.0.8` (`1000800`).

### Fixed

- Resolved adapter sync drift on `.agent/workflows/atelier-release.md`.

### Removed

- Archived the previous `v1.0.7` changelog byte-for-byte at `docs/history/app/v1.0.7/release/reports/previous-changelog.txt`.

### Tests

- Verified headless PySide6 and full unit suite via `.venv/bin/pytest -q`, plus `ruff`, `mypy`, `taplo`, `shellcheck`, `shfmt`, `actionlint`, `tools/test_release.py`, `tools/docs/manage.py check`, `atelierctl lint --all`, and `atelierctl governance audit`.

### Verified

- Verified `VersionPill` renders `v1.0.8 (1000800)` without clipping at `1280x800` in both Parchment and Mahogany themes.

### Known limitations

- Windows Inno Setup and WiX installers continue to build on `windows-latest` CI runners.

**Version code/name: 1000800 / 1.0.8.**
