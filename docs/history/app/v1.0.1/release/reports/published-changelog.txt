## v1.0.1 (2026-12-08)

# Single-source packaging parity, PKGBUILD PYTHONPATH, and pip export flags

CTFd Dabadaba Scrawl `v1.0.1` (`1000100`) codifies single-source packaging parity (`render_version.py`), clean `archlinux:latest` `makepkg` `check()` imports, and isolated PyInstaller wheel/dependency staging for `.deb` and `.rpm` packages.

### Added

- Added `packaging/scripts/render_version.py` parity verification across `version.txt`, `pyproject.toml`, `__init__.py`, `PKGBUILD`, `nfpm.yaml`, `setup.iss`, and `Package.wxs`.

### Changed

- Archived `v1.0.0` changelog to `docs/history/app/v1.0.0/release/reports/published-changelog.txt` and refreshed `docs/` indices for `1.0.1` (`1000100`).

### Fixed

- Fixed `PKGBUILD` `check()` import path (`PYTHONPATH="$PWD/src"`) and PyInstaller Debian container installs (`--no-hashes --no-deps`).

### Removed

- Excluded generated packaging/stage/dist scratch outputs from Git tracking.

### Tests

- Passed `91` pytest unit, mock E2E, portable isolation, First-Run Setup Wizard, packaging metadata parity, and headless GUI tests (`QT_QPA_PLATFORM=offscreen`) across Linux and `windows-latest`, plus `uv run --locked ruff check .`.

### Verified

- Built and verified `ctfd-dabadaba-scrawl-1.0.1-1-any.pkg.tar.zst` (`ubuntu-latest` / `archlinux:latest` `makepkg` + `namcap`), `ctfd-dabadaba-scrawl-1.0.1-linux-amd64.deb` & `ctfd-dabadaba-scrawl-1.0.1-linux-x86_64.rpm` (`ubuntu-latest` / `debian:bookworm` PyInstaller + `nfpm`), `ctfd-dabadaba-scrawl-1.0.1-win-x64-setup.exe` (`windows-latest` Inno Setup 7), `ctfd-dabadaba-scrawl-1.0.1-win-x64.msi` (`windows-latest` WiX `5.0.2` + ICE validation), `ctfd-dabadaba-scrawl-1.0.1-windows-x64-portable.zip` (`windows-latest` PyInstaller + `portable.flag`), `ctfd_dabadaba_scrawl-1.0.1-py3-none-any.whl`, `ctfd_dabadaba_scrawl-1.0.1.tar.gz`, and unified `SHA256SUMS`.
- Verified `tools/version_code.py --check` (`1.0.1 1000100`), `packaging/scripts/render_version.py --check`, `tools/docs/manage.py check`, `desktop-file-validate`, `atelier-daemon scan-secrets --staged`, and `atelierctl governance --offline audit --repo . --include-global-codex` (`9/9` pass).
- License basis: MIT (`LICENSE`) for application code, bundling Qt6 (`PySide6-Essentials`, LGPL-3.0) with Inno Setup and WiX MS-RL installer packaging.

### Known limitations

- Windows `.exe`, `.msi`, and portable binaries are unsigned; Windows SmartScreen may warn on first run—verify `SHA256SUMS` after download before installing.
- Interactive Wayland portal dialogs and Windows GUI installer walkthroughs are deferred to manual desktop smoke checks beyond headless CI.

**Version code/name: 1000100 / 1.0.1.**
