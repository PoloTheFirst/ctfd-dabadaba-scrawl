## v1.0.6 (2026-12-08)

# WiX GeneratedDir parameterization and verbatim auto-published releases

CTFd Dabadaba Scrawl `v1.0.6` (`1000600`) parameterizes `$(var.GeneratedDir)` for repo-root WiX 5.0.2 builds and publishes verified Linux, Windows, and Python packages automatically with verbatim `CHANGELOG.md` release notes under Atelier Cockpit guidelines.

### Added

- Added `$(var.GeneratedDir)` (`-d "GeneratedDir=..."` with `..\generated` fallback) in `Package.wxs` and `.github/workflows/release.yml` (`draft: false`).

### Changed

- Archived `v1.0.5` changelog to `docs/history/app/v1.0.5/release/reports/published-changelog.txt` and updated version metadata to `1.0.6` (`1000600`).

### Fixed

- Resolved `WIX0103` generated icon/banner/RTF asset lookup when `wix build` invokes from repository root.

### Removed

- Removed implicit relative-to-`.wxs` path assumptions in `Package.wxs` and manual draft gating from `.github/workflows/release.yml`.

### Tests

- Passed `91` pytest unit, mock E2E, portable isolation, First-Run Setup Wizard, packaging metadata parity, and headless GUI tests (`QT_QPA_PLATFORM=offscreen`) across Linux and `windows-latest`, plus `uv run --locked ruff check .`.

### Verified

- Built and verified `ctfd-dabadaba-scrawl-1.0.6-1-any.pkg.tar.zst` (`ubuntu-latest` / `archlinux:latest` `makepkg` + `namcap`), `ctfd-dabadaba-scrawl-1.0.6-linux-amd64.deb` & `ctfd-dabadaba-scrawl-1.0.6-linux-x86_64.rpm` (`ubuntu-latest` / `debian:bookworm` PyInstaller + `nfpm`), `ctfd-dabadaba-scrawl-1.0.6-win-x64-setup.exe` (`windows-latest` Inno Setup 7), `ctfd-dabadaba-scrawl-1.0.6-win-x64.msi` (`windows-latest` WiX `5.0.2` + ICE validation), `ctfd-dabadaba-scrawl-1.0.6-windows-x64-portable.zip` (`windows-latest` PyInstaller + `portable.flag`), `ctfd_dabadaba_scrawl-1.0.6-py3-none-any.whl`, `ctfd_dabadaba_scrawl-1.0.6.tar.gz`, and unified `SHA256SUMS`.
- Verified `tools/version_code.py --check` (`1.0.6 1000600`), `packaging/scripts/render_version.py --check`, `tools/docs/manage.py check`, `desktop-file-validate`, `atelier-daemon scan-secrets --staged`, and `atelierctl governance --offline audit --repo . --include-global-codex` (`9/9` pass).
- License basis: MIT (`LICENSE`) for application code, bundling Qt6 (`PySide6-Essentials`, LGPL-3.0) with Inno Setup and WiX MS-RL installer packaging.

### Known limitations

- Windows `.exe`, `.msi`, and portable binaries are unsigned; Windows SmartScreen may warn on first run—verify `SHA256SUMS` after download before installing.
- Interactive Wayland portal dialogs and Windows GUI installer walkthroughs are deferred to manual desktop smoke checks beyond headless CI.

**Version code/name: 1000600 / 1.0.6.**
