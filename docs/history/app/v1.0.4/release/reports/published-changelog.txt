## v1.0.4 (2026-12-08)

# Pinned WiX 5.0.2 toolchain parity and simplified release asset globs

CTFd Dabadaba Scrawl `v1.0.4` (`1000400`) pins matching `wix` `5.0.2` CLI and `WixToolset.UI.wixext/5.0.2` NuGet extension versions alongside explicit `.dotnet\tools` PATH wiring on `windows-latest`.

### Added

- Pinned `wix --version 5.0.2` and `WixToolset.UI.wixext/5.0.2` with `$env:USERPROFILE\.dotnet\tools` PATH prefix in `.github/workflows/release.yml`.

### Changed

- Archived `v1.0.3` changelog to `docs/history/app/v1.0.3/release/reports/published-changelog.txt`, simplified `action-gh-release` asset globs, and updated metadata to `1.0.4` (`1000400`).

### Fixed

- Prevented `WIX6101` / `WIX0144` extension major-version mismatch between WiX v5 CLI and newer unpinned NuGet UI extensions.

### Removed

- Removed unpinned `wix extension add -g WixToolset.UI.wixext` lookup.

### Tests

- Passed `91` pytest unit, mock E2E, portable isolation, First-Run Setup Wizard, packaging metadata parity, and headless GUI tests (`QT_QPA_PLATFORM=offscreen`) across Linux and `windows-latest`, plus `uv run --locked ruff check .`.

### Verified

- Built and verified `ctfd-dabadaba-scrawl-1.0.4-1-any.pkg.tar.zst` (`ubuntu-latest` / `archlinux:latest` `makepkg` + `namcap`), `ctfd-dabadaba-scrawl-1.0.4-linux-amd64.deb` & `ctfd-dabadaba-scrawl-1.0.4-linux-x86_64.rpm` (`ubuntu-latest` / `debian:bookworm` PyInstaller + `nfpm`), `ctfd-dabadaba-scrawl-1.0.4-win-x64-setup.exe` (`windows-latest` Inno Setup 7), `ctfd-dabadaba-scrawl-1.0.4-win-x64.msi` (`windows-latest` WiX `5.0.2` + ICE validation), `ctfd-dabadaba-scrawl-1.0.4-windows-x64-portable.zip` (`windows-latest` PyInstaller + `portable.flag`), `ctfd_dabadaba_scrawl-1.0.4-py3-none-any.whl`, `ctfd_dabadaba_scrawl-1.0.4.tar.gz`, and unified `SHA256SUMS`.
- Verified `tools/version_code.py --check` (`1.0.4 1000400`), `packaging/scripts/render_version.py --check`, `tools/docs/manage.py check`, `desktop-file-validate`, `atelier-daemon scan-secrets --staged`, and `atelierctl governance --offline audit --repo . --include-global-codex` (`9/9` pass).
- License basis: MIT (`LICENSE`) for application code, bundling Qt6 (`PySide6-Essentials`, LGPL-3.0) with Inno Setup and WiX MS-RL installer packaging.

### Known limitations

- Windows `.exe`, `.msi`, and portable binaries are unsigned; Windows SmartScreen may warn on first run—verify `SHA256SUMS` after download before installing.
- Interactive Wayland portal dialogs and Windows GUI installer walkthroughs are deferred to manual desktop smoke checks beyond headless CI.

**Version code/name: 1000400 / 1.0.4.**
