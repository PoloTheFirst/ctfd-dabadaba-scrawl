# CTFd Dabadaba Scrawl

Desktop CTFd REST API v1 archiver with lossless bijective cross-platform filename transliteration, smart magic-byte/extension `.tar.gz` bundling, Atelier Sophie dual-theme styling (Parchment & Mahogany), and native Linux `xdg-desktop-portal` folder dialogs.

**Release:** `v1.0.0` · version code `1000000` · [release notes](CHANGELOG.md) · [version map](docs/VERSIONS.md)

## New in v1.0.0

CTFd Dabadaba Scrawl `v1.0.0` (`1000000`) is the first cross-platform release: a PySide6 desktop archiver for CTFd API v1 competitions with mathematically bijective filename transliteration, deterministic attachment bundling, and Atelier Sophie Parchment/Mahogany theming.

- **Desktop archiver:** Qt 6 GUI with CTFd URL normalization, native folder picker, memory-only API-key entry with opt-in OS keyring, background crawling, and a skippable 3-step First-Run Setup Wizard.
- **Lossless archives:** bijective transliteration with a `240`-byte UTF-8 truncation guard, magic-byte/extension compression detection, deterministic `<Sanitized_Challenge_Name>.tar.gz` bundling, and negative-constraint `README.md` output that omits solves, likes, and ratings.
- **Packaging from one identity:** Arch `PKGBUILD`, Debian/RPM `nfpm.yaml`, Inno Setup 7 `.exe`, WiX `5.0.2` `.msi`, Windows Portable `.zip`, and Python wheel/sdist driven by `version.txt` and published together with `SHA256SUMS`.

## Quick Commands

```sh
# Install locked dependencies (Python >= 3.11 via uv)
uv sync --locked --dev

# Launch the desktop application
uv run --locked ctfd-dabadaba-scrawl

# Lint & run the full local unit, mock CTFd E2E, and headless 1280x800 GUI test suite
uv run --locked ruff check .
QT_QPA_PLATFORM=offscreen uv run --locked pytest -v

# Verify version parity, documentation catalog, and Freedesktop desktop file
python3 tools/version_code.py --check
python3 tools/docs/manage.py check
desktop-file-validate packaging/online.p2nd.ctfd-dabadaba-scrawl.desktop
```

## Features

- **CTFd REST API v1 Crawling:** Queries `/api/v1/challenges`, `/api/v1/challenges/{id}`, and `/api/v1/hints/{id}` using `Authorization: Token <api_key>`, normalizing pasted `/challenges` URLs and handling `302 /login` auth redirects, `403` teamless-account errors, `429 Retry-After` rate limits, and locked prerequisite challenges gracefully.
- **Bijective Cross-Platform Transliteration:** Losslessly encodes forbidden filesystem characters, ASCII control bytes, trailing dots/spaces, and Windows reserved device names so `decode_bijective(encode_bijective(s)) == s`. Includes Discord attachment, channel/thread, and Markdown escaping helpers. See [docs/TRANSLITERATION.md](docs/TRANSLITERATION.md).
- **Smart Attachment Archiving:** Detects already-compressed files via both magic bytes and extensions (`.zip`, `.tar.gz`, `.tgz`, `.7z`, `.rar`, `.xz`, `.bz2`, `.zst`, `.gz`, `.tar`) to keep them as-is; bundles uncompressed files into deterministic `<Sanitized_Challenge_Name>.tar.gz` archives with collision disambiguation (`_files.tar.gz`) and extracts external links into `README.md`.
- **Clean Challenge Metadata:** Generates root and per-challenge `README.md` archives while strictly omitting likes, upvotes/downvotes, ratings, and solve counts.
- **Credential Hygiene:** Keeps CTFd API keys in memory by default with opt-in OS Secret Service / KWallet keyring storage, cross-origin auth header stripping on redirects, and automatic log redaction.

## Architecture Overview

`ctfd-dabadaba-scrawl` (or `python -m ctfd_scrawl`) opens a PySide6 window that takes a CTFd base URL, an API key, and an output folder. `ctfd_client.py` normalizes the URL and queries `/api/v1/...` with `Authorization: Token`; `crawler.py` walks unlocked challenges and hints; `archiver.py` keeps compressed attachments or bundles uncompressed ones into deterministic `.tar.gz` archives; `markdown_gen.py` writes the root index and one `README.md` per challenge. `paths.py` resolves portable, XDG, and `%APPDATA%` locations while `secrets.py` owns API-key lifetime. See the [Architecture Blueprint](docs/ARCHITECTURE.md) for module boundaries, output layout, and trust boundaries.

## Configuration & Secret Boundary

- **Settings:** the window keeps theme, output-folder, and last-run preferences as JSON in the resolved config directory: `--config-dir PATH`, `config/` beside the executable with `--portable` (or an adjacent `portable.flag`), otherwise XDG config on Linux and `%APPDATA%` on Windows.
- **API keys:** held in memory for the session by default. OS Secret Service / KWallet persistence through `keyring` is strictly opt-in and disabled in Portable mode; keys never enter `.env` files, logs, or generated archives. The active key is redacted from log lines, status banners, and exceptions, and cross-origin attachment redirects drop the `Authorization` header.
- **Tests:** fixtures use throwaway CTFd URLs and placeholder credentials, so the suite runs without any real secret.

## Linux Desktop Integration & Packaging

- **CLI flags:** `--version` (prints SemVer and 7-digit code), `--no-first-run` (skips the 3-step onboarding wizard), `--portable` (stores `config/` and `archives/` strictly beside the executable with zero OS keyring/Registry/AppData writes), and `--config-dir PATH`.
- **Distributions:** Native recipes live under `packaging/arch/PKGBUILD` (Arch/CachyOS), `packaging/linux/nfpm.yaml` (`.deb`/`.rpm`), `packaging/windows/inno/setup.iss` (Inno Setup 7 `.exe`), `packaging/windows/wix/` (WiX `.msi`), and `packaging/windows/portable/` (Portable zip) via `.github/workflows/release.yml`.

Install the Freedesktop `.desktop` launcher and `hicolor` icon hierarchy for Wayland / KDE Plasma 6 / GNOME taskbars and application menus:

```sh
python3 scripts/install-desktop.py --exec-cmd "uv run --directory /home/demo/ctfd-dabadaba-scrawl ctfd-dabadaba-scrawl"
```

## Documentation

- [Documentation Index](docs/README.md)
- [Architecture Blueprint](docs/ARCHITECTURE.md)
- [Bijective Transliteration Specification](docs/TRANSLITERATION.md)
- [Version Map](docs/VERSIONS.md)
- [Project Manifest](atelier.yaml)
- [Agent Instructions](AGENTS.md)
- [Security Policy](SECURITY.md)
- [Current Release Notes](CHANGELOG.md)
