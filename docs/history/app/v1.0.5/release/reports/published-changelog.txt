## v1.0.5 (2026-12-08)

# WiX v5 Package.wxs AllowAbsent and Dialogs.wxs Publish Condition conformance

CTFd Dabadaba Scrawl `v1.0.5` (`1000500`) aligns `packaging/windows/wix/Package.wxs` and `Dialogs.wxs` with WiX v5 schema rules (`AllowAbsent="no"` and `<Publish Condition="..." />`).

### Added

- Explicit WiX v5 `AllowAbsent="no"` on `CoreAppFeature` and `Condition="NOT Installed"` attribute on `VerifyReadyDlg` Back transition.

### Changed

- Archived `v1.0.4` changelog to `docs/history/app/v1.0.4/release/reports/published-changelog.txt` and updated version metadata to `1.0.5` (`1000500`).

### Fixed

- Resolved `WIX0004` (`Absent` replaced by `AllowAbsent`) and `WIX0400` (illegal inner condition text on `<Publish>`) in WiX 5.0.2.

### Removed

- Removed legacy WiX v3 `Absent` attribute and `<Publish>` inner text conditions.

### Tests

- Passed `91` pytest unit, mock E2E, portable isolation, First-Run Setup Wizard, packaging metadata parity, and headless GUI tests (`QT_QPA_PLATFORM=offscreen`) across Linux and `windows-latest`, plus `uv run --locked ruff check .`.

### Verified

- Built and verified `ctfd-dabadaba-scrawl-1.0.5-1-any.pkg.tar.zst` (`ubuntu-latest` / `archlinux:latest` `makepkg` + `namcap`), `ctfd-dabadaba-scrawl-1.0.5-linux-amd64.deb` & `ctfd-dabadaba-scrawl-1.0.5-linux-x86_64.rpm` (`ubuntu-latest` / `debian:bookworm` PyInstaller + `nfpm`), `ctfd-dabadaba-scrawl-1.0.5-win-x64-setup.exe` (`windows-latest` Inno Setup 7), `ctfd-dabadaba-scrawl-1.0.5-win-x64.msi` (`windows-latest` WiX `5.0.2` + ICE validation), `ctfd-dabadaba-scrawl-1.0.5-windows-x64-portable.zip` (`windows-latest` PyInstaller + `portable.flag`), `ctfd_dabadaba_scrawl-1.0.5-py3-none-any.whl`, `ctfd_dabadaba_scrawl-1.0.5.tar.gz`, and unified `SHA256SUMS`.
- Verified `tools/version_code.py --check` (`1.0.5 1000500`), `packaging/scripts/render_version.py --check`, `tools/docs/manage.py check`, `desktop-file-validate`, `atelier-daemon scan-secrets --staged`, and `atelierctl governance --offline audit --repo . --include-global-codex` (`9/9` pass).
- License basis: MIT (`LICENSE`) for application code, bundling Qt6 (`PySide6-Essentials`, LGPL-3.0) with Inno Setup and WiX MS-RL installer packaging.

### Known limitations

- Windows `.exe`, `.msi`, and portable binaries are unsigned; Windows SmartScreen may warn on first run—verify `SHA256SUMS` after download before installing.
- Interactive Wayland portal dialogs and Windows GUI installer walkthroughs are deferred to manual desktop smoke checks beyond headless CI.

**Version code/name: 1000500 / 1.0.5.**
