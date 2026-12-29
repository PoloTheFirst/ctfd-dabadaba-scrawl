<p align="center"><img src="docs/ui/ctfd-dabadaba-scrawl-logo.png" width="92" height="92" alt="Manuscript with an export arrow"></p>

<h1 align="center">CTFd Dabadaba Scrawl</h1>

<p align="center"><strong>Save a CTFd event as a local archive with readable filenames.</strong></p>

<p align="center">
  <a href="CHANGELOG.md"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/badges/version.svg"><source media="(prefers-color-scheme: light)" srcset="docs/badges/version.svg"><img src="https://img.shields.io/badge/source-1.0.10--dev.1-563545?style=flat&amp;labelColor=80435c" alt="Source 1.0.10-dev.1"></picture></a>
  <a href="#features"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/badges/feature.svg"><source media="(prefers-color-scheme: light)" srcset="docs/badges/feature.svg"><img src="https://img.shields.io/badge/CTFd_API-v1-fcdde6?style=flat&amp;labelColor=80435c" alt="CTFd API v1"></picture></a>
  <a href="#quick-start"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/badges/platform.svg"><source media="(prefers-color-scheme: light)" srcset="docs/badges/platform.svg"><img src="https://img.shields.io/badge/Qt_desktop-fff1dc?style=flat&amp;labelColor=80435c" alt="Qt desktop"></picture></a>
</p>

<p align="center"><a href="https://github.com/PoloTheFirst/ctfd-dabadaba-scrawl/releases/tag/v1.0.9"><strong>Latest v1.0.9</strong></a> · <a href="https://github.com/PoloTheFirst/ctfd-dabadaba-scrawl/releases/tag/v1.0.10-dev.1">Source preview v1.0.10-dev.1</a> · Unreleased as stable · <a href="#quick-start">Quick start</a> · <a href="docs/README.md">Guides</a></p>

## Features

<table>

<tr>
<td width="50%" valign="middle">

### Choose an output folder

Keep each event in its own directory so you can inspect the result before adding it to a collection.

[Export layout →](docs/ARCHITECTURE.md)

</td>
<td width="50%" align="center" valign="middle">

<a href="docs/ui/export-light.png"><img src="docs/ui/export-light.png" alt="Export form in Parchment" width="100%"></a>

</td>
</tr>

<tr>
<td width="50%" valign="middle">

### Recognize a file later

Check how titles become local filenames and how the exporter handles non-Latin characters.

[Filename rules →](docs/TRANSLITERATION.md)

</td>
<td width="50%" align="center" valign="middle">

<a href="docs/ui/export-dark.png"><img src="docs/ui/export-dark.png" alt="Export form in Mahogany" width="100%"></a>

</td>
</tr>
</table>

## Quick start

In the development build, enter the event URL and API key under **Competition**. Check the folder, parent directory and file policy under **Destination**. Select **Start crawl** and follow the results beside **Activity**. Drag the divider to give the table or log more room.

Scrawl remembers the event URL, folder and destination on this device. **Forget inputs** clears that form and keeps existing exports and keyring entries.

1. Pick the package for your operating system and verify its checksum.
2. Choose an empty output folder for a permitted event export.
3. Check the resulting index and filenames before sharing any material.

Keep a previous export intact until the new one has been checked. Use a fresh directory if an export stops early.

### Resume or clear a form

Scrawl remembers the competition URL, folder name and destination in `last-export.json` in the app’s settings folder. Portable installations keep this file beside their other settings. A restart returns to incremental sync. Check the destination and press **Start crawl** to run an export.

Use **Forget inputs** to clear this form on a shared computer. This leaves the archive and any OS keyring entry intact. Use **Clear Saved** with the original URL selected to remove a saved key. URL queries, fragments, API keys and the overwrite choice stay out of the form file.

## Documentation

[Security](SECURITY.md) · [Documentation](docs/README.md) · [Release guide](docs/STATUS.md) · [Working notes](CHANGELOG.md)

Run `python3 tools/version_code.py --check --json` from the project root to check the source version and build code.

## Reference

<details>
<summary>Quick Commands</summary>

### Quick Commands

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

</details>

<details>
<summary>Architecture Overview</summary>

### Architecture Overview

`ctfd-dabadaba-scrawl` (or `python -m ctfd_scrawl`) opens a PySide6 window that takes a CTFd base URL, an API key, and an output folder. `ctfd_client.py` normalizes the URL and queries `/api/v1/...` with `Authorization: Token`; `crawler.py` walks unlocked challenges and hints; `archiver.py` keeps compressed attachments or bundles uncompressed ones into deterministic `.tar.gz` archives; `markdown_gen.py` writes the root index and one `README.md` per challenge. `paths.py` resolves portable, XDG, and `%APPDATA%` locations while `secrets.py` owns API-key lifetime. See the [Architecture Blueprint](docs/ARCHITECTURE.md) for module boundaries, output layout, and trust boundaries.

</details>

<details>
<summary>Configuration &amp; Secret Boundary</summary>

### Configuration & Secret Boundary

- **Settings:** the window keeps theme, output-folder, and last-run preferences as JSON in the resolved config directory: `--config-dir PATH`, `config/` beside the executable with `--portable` (or an adjacent `portable.flag`), otherwise XDG config on Linux and `%APPDATA%` on Windows.
- **API keys:** held in memory for the session by default. OS Secret Service / KWallet persistence through `keyring` is strictly opt-in and disabled in Portable mode; keys never enter `.env` files, logs, or generated archives. The active key is redacted from log lines, status banners, and exceptions, and cross-origin attachment redirects drop the `Authorization` header.
- **Tests:** fixtures use throwaway CTFd URLs and placeholder credentials, so the suite runs without any real secret.

</details>

<details>
<summary>Linux Desktop Integration &amp; Packaging</summary>

### Linux Desktop Integration & Packaging

- **CLI flags:** `--version` (prints SemVer and 7-digit code), `--no-first-run` (skips the 3-step onboarding wizard), `--portable` (stores `config/` and `archives/` strictly beside the executable with zero OS keyring/Registry/AppData writes), and `--config-dir PATH`.
- **Distributions:** Native recipes live under `packaging/arch/PKGBUILD` (Arch/CachyOS), `packaging/linux/nfpm.yaml` (`.deb`/`.rpm`), `packaging/windows/inno/setup.iss` (Inno Setup 7 `.exe`), `packaging/windows/wix/` (WiX `.msi`), and `packaging/windows/portable/` (Portable zip) via `.github/workflows/release.yml`.

Install the Freedesktop `.desktop` launcher and `hicolor` icon hierarchy for Wayland / KDE Plasma 6 / GNOME taskbars and application menus:

```sh
python3 scripts/install-desktop.py --exec-cmd "uv run --directory $HOME/ctfd-dabadaba-scrawl ctfd-dabadaba-scrawl"
```

</details>
