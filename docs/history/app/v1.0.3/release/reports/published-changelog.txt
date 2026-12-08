## v1.0.3 (2026-12-08)

# Arch Docker /tmp/build UID isolation and Inno Setup root-depth paths

CTFd Dabadaba Scrawl `v1.0.3` (`1000300`) isolates Arch container `makepkg` builds under `/tmp/build` to preserve runner file ownership for `nfpm` and fixes three-level relative paths (`..\..\..`) in Inno Setup 7.

### Added

- Added isolated `/tmp/build` staging in `.github/workflows/release.yml` restoring host UID/GID ownership only on the output `.pkg.tar.zst`.

### Changed

- Archived `v1.0.2` changelog to `docs/history/app/v1.0.2/release/reports/published-changelog.txt` and updated version metadata to `1.0.3` (`1000300`).

### Fixed

- Eliminated `permission denied` on `nfpm` `.deb` output caused by container `chown`, and corrected `LicenseFile` / `OutputDir` depth in `packaging/windows/inno/setup.iss`.

### Removed

- Removed direct `/work` ownership mutation inside the Arch packaging container.

### Tests

- Passed `91` pytest unit, mock E2E, portable isolation, First-Run Setup Wizard, packaging metadata parity, and headless GUI tests (`QT_QPA_PLATFORM=offscreen`) across Linux and `windows-latest`, plus `uv run --locked ruff check .`.

### Verified

- Built and verified `ctfd-dabadaba-scrawl-1.0.3-1-any.pkg.tar.zst` (`ubuntu-latest` / `archlinux:latest` `makepkg` + `namcap`), `ctfd-dabadaba-scrawl-1.0.3-linux-amd64.deb` & `ctfd-dabadaba-scrawl-1.0.3-linux-x86_64.rpm` (`ubuntu-latest` / `debian:bookworm` PyInstaller + `nfpm`), `ctfd-dabadaba-scrawl-1.0.3-win-x64-setup.exe` (`windows-latest` Inno Setup 7), `ctfd-dabadaba-scrawl-1.0.3-win-x64.msi` (`windows-latest` WiX `5.0.2` + ICE validation), `ctfd-dabadaba-scrawl-1.0.3-windows-x64-portable.zip` (`windows-latest` PyInstaller + `portable.flag`), `ctfd_dabadaba_scrawl-1.0.3-py3-none-any.whl`, `ctfd_dabadaba_scrawl-1.0.3.tar.gz`, and unified `SHA256SUMS`.
- Verified `tools/version_code.py --check` (`1.0.3 1000300`), `packaging/scripts/render_version.py --check`, `tools/docs/manage.py check`, `desktop-file-validate`, `atelier-daemon scan-secrets --staged`, and `atelierctl governance --offline audit --repo . --include-global-codex` (`9/9` pass).
- License basis: MIT (`LICENSE`) for application code, bundling Qt6 (`PySide6-Essentials`, LGPL-3.0) with Inno Setup and WiX MS-RL installer packaging.

### Known limitations

- Windows `.exe`, `.msi`, and portable binaries are unsigned; Windows SmartScreen may warn on first run—verify `SHA256SUMS` after download before installing.
- Interactive Wayland portal dialogs and Windows GUI installer walkthroughs are deferred to manual desktop smoke checks beyond headless CI.

**Version code/name: 1000300 / 1.0.3.**
