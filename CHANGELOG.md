## v1.0.0 (2026-12-07)

# Initial cross-platform release of CTFd Dabadaba Scrawl

CTFd Dabadaba Scrawl `v1.0.0` (`1000000`) delivers a PySide6 desktop utility for archiving CTFd API v1 competitions with mathematically bijective filename transliteration, `portable.flag` isolation, an in-app First-Run Setup Wizard, and non-interactive Linux plus GUI/Portable Windows release packages.

### Added

- Desktop Qt 6 (`PySide6-Essentials`) GUI with CTFd URL normalization, native folder picker, memory-only API key input with opt-in OS keyring, and Parchment/Mahogany Atelier Sophie themes.
- Bijective transliteration module (`transliteration.py`) with 240-byte UTF-8 truncation guard, Discord formatting helpers (`discord_compat.py`), crawler, magic-byte/extension archiver, and negative-constraint `README.md` generator.
- Added `paths.py` (`--portable` / `portable.flag` isolation) and `gui/first_run.py` (`FirstRunWizard`) plus Arch `PKGBUILD`, Debian/RPM `nfpm.yaml`, Inno Setup 7 `.exe`, WiX `5.0.2` `.msi`, and Windows Portable `.zip` pipelines.

### Changed

- Initial cross-platform release (`v1.0.0` / `1000000`) aligned with Atelier Cockpit packaging and release hygiene standards.

### Fixed

- Hardened crawler and archiver against `302 /login` HTML redirects, `403` teamless accounts, `429 Retry-After` rate limits, cross-origin credential leakage, symlink writes, and API key log exposure.

### Removed

- None in initial release; gitignored raw local prompts under `docs/prompts/local/`.

### Tests

- Passed `91` pytest unit, mock E2E, portable isolation, First-Run Setup Wizard, packaging metadata parity, and headless GUI tests (`QT_QPA_PLATFORM=offscreen`) across Linux and `windows-latest`, plus `uv run --locked ruff check .`.

### Verified

- Built and verified `ctfd-dabadaba-scrawl-1.0.0-1-any.pkg.tar.zst` (`ubuntu-latest` / `archlinux:latest` `makepkg` + `namcap`), `ctfd-dabadaba-scrawl-1.0.0-linux-amd64.deb` & `ctfd-dabadaba-scrawl-1.0.0-linux-x86_64.rpm` (`ubuntu-latest` / `debian:bookworm` PyInstaller + `nfpm`), `ctfd-dabadaba-scrawl-1.0.0-win-x64-setup.exe` (`windows-latest` Inno Setup 7), `ctfd-dabadaba-scrawl-1.0.0-win-x64.msi` (`windows-latest` WiX `5.0.2` + ICE validation), `ctfd-dabadaba-scrawl-1.0.0-windows-x64-portable.zip` (`windows-latest` PyInstaller + `portable.flag`), `ctfd_dabadaba_scrawl-1.0.0-py3-none-any.whl`, `ctfd_dabadaba_scrawl-1.0.0.tar.gz`, and unified `SHA256SUMS`.
- Verified `tools/version_code.py --check` (`1.0.0 1000000`), `packaging/scripts/render_version.py --check`, `tools/docs/manage.py check`, `desktop-file-validate`, `atelier-daemon scan-secrets --staged`, and `atelierctl governance --offline audit --repo . --include-global-codex` (`9/9` pass).
- License basis: MIT (`LICENSE`) for application code, bundling Qt6 (`PySide6-Essentials`, LGPL-3.0) with Inno Setup and WiX MS-RL installer packaging.

### Known limitations

- Windows `.exe`, `.msi`, and portable binaries are unsigned; Windows SmartScreen may warn on first run—verify `SHA256SUMS` after download before installing.
- Interactive Wayland portal dialogs and Windows GUI installer walkthroughs are deferred to manual desktop smoke checks beyond headless CI.

**Version code/name: 1000000 / 1.0.0.**
