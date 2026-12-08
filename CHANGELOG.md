## v1.0.2 (2026-12-08)

# Windows atomic preferences replacement, CRLF .gitattributes, and nFPM v2.41 schema

CTFd Dabadaba Scrawl `v1.0.2` (`1000200`) resolves Windows file-handle locking during preference writes, enforces LF checkouts via `.gitattributes` for desktop assets, and aligns `packaging/linux/nfpm.yaml` with `nfpm` v2.41+.

### Added

- Added `.gitattributes` (`* text=auto eol=lf` with binary and Windows batch exceptions) and cross-platform write-denial coverage in `tests/test_paths_and_first_run.py`.

### Changed

- Archived `v1.0.1` changelog to `docs/history/app/v1.0.1/release/reports/published-changelog.txt` and updated version metadata to `1.0.2` (`1000200`).

### Fixed

- Closed `NamedTemporaryFile` handle prior to `os.replace()` in `paths.py` (`WinError 32`), guarded `os.geteuid` on `win32`, and removed unsupported `overrides.*.arch` keys in `nfpm.yaml`.

### Removed

- Removed duplicate format-level `arch` overrides from `packaging/linux/nfpm.yaml`.

### Tests

- Passed `91` pytest unit, mock E2E, portable isolation, First-Run Setup Wizard, packaging metadata parity, and headless GUI tests (`QT_QPA_PLATFORM=offscreen`) across Linux and `windows-latest`, plus `uv run --locked ruff check .`.

### Verified

- Built and verified `ctfd-dabadaba-scrawl-1.0.2-1-any.pkg.tar.zst` (`ubuntu-latest` / `archlinux:latest` `makepkg` + `namcap`), `ctfd-dabadaba-scrawl-1.0.2-linux-amd64.deb` & `ctfd-dabadaba-scrawl-1.0.2-linux-x86_64.rpm` (`ubuntu-latest` / `debian:bookworm` PyInstaller + `nfpm`), `ctfd-dabadaba-scrawl-1.0.2-win-x64-setup.exe` (`windows-latest` Inno Setup 7), `ctfd-dabadaba-scrawl-1.0.2-win-x64.msi` (`windows-latest` WiX `5.0.2` + ICE validation), `ctfd-dabadaba-scrawl-1.0.2-windows-x64-portable.zip` (`windows-latest` PyInstaller + `portable.flag`), `ctfd_dabadaba_scrawl-1.0.2-py3-none-any.whl`, `ctfd_dabadaba_scrawl-1.0.2.tar.gz`, and unified `SHA256SUMS`.
- Verified `tools/version_code.py --check` (`1.0.2 1000200`), `packaging/scripts/render_version.py --check`, `tools/docs/manage.py check`, `desktop-file-validate`, `atelier-daemon scan-secrets --staged`, and `atelierctl governance --offline audit --repo . --include-global-codex` (`9/9` pass).
- License basis: MIT (`LICENSE`) for application code, bundling Qt6 (`PySide6-Essentials`, LGPL-3.0) with Inno Setup and WiX MS-RL installer packaging.

### Known limitations

- Windows `.exe`, `.msi`, and portable binaries are unsigned; Windows SmartScreen may warn on first run—verify `SHA256SUMS` after download before installing.
- Interactive Wayland portal dialogs and Windows GUI installer walkthroughs are deferred to manual desktop smoke checks beyond headless CI.

**Version code/name: 1000200 / 1.0.2.**
