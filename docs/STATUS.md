<h1 align="center">CTFd Dabadaba Scrawl · Release guide</h1>

<p align="center"><a href="../README.md">Home</a> · <a href="README.md">Guides</a> · <a href="VERSIONS.md">Versions</a> · <a href="FILE_INDEX.md">Files</a></p>

[GitHub Latest · v1.0.9](https://github.com/PoloTheFirst/ctfd-dabadaba-scrawl/releases/tag/v1.0.9) · [Source 1.0.10-dev.1](../README.md)

## v1.0.9

Scrawl remembers the competition, folder name and destination. Reopening the app restores those fields in incremental mode and waits for you to start.

[Release notes and downloads](https://github.com/PoloTheFirst/ctfd-dabadaba-scrawl/releases/tag/v1.0.9) · [Tagged files](https://github.com/PoloTheFirst/ctfd-dabadaba-scrawl/tree/v1.0.9) · [History](https://github.com/PoloTheFirst/ctfd-dabadaba-scrawl/commits/937e83ec54fb1dff7f1622a59d7f3e43d46688d4/)

## Getting started

1. Pick the package for your operating system and verify its checksum.
2. Review the restored competition, folder and destination. Choose **Forget inputs** to clear the form or **Start Crawl** to begin.
3. Check the resulting index and filenames before sharing any material.

Keep a previous export intact until the new one has been checked. Use a fresh directory if an export stops early.

Source **1.0.10-dev.1** · Build **1000901**

Unreleased source changes are tracked separately from GitHub Latest. Use the tagged files above to reproduce v1.0.9.

## Downloads

| Attached file | Bytes |
| --- | ---: |
| [`ctfd-dabadaba-scrawl-1.0.9-1-any.pkg.tar.zst`](https://github.com/PoloTheFirst/ctfd-dabadaba-scrawl/releases/download/v1.0.9/ctfd-dabadaba-scrawl-1.0.9-1-any.pkg.tar.zst) | 177,657 |
| [`ctfd-dabadaba-scrawl-1.0.9-linux-amd64.deb`](https://github.com/PoloTheFirst/ctfd-dabadaba-scrawl/releases/download/v1.0.9/ctfd-dabadaba-scrawl-1.0.9-linux-amd64.deb) | 77,002,734 |
| [`ctfd-dabadaba-scrawl-1.0.9-linux-x86_64.rpm`](https://github.com/PoloTheFirst/ctfd-dabadaba-scrawl/releases/download/v1.0.9/ctfd-dabadaba-scrawl-1.0.9-linux-x86_64.rpm) | 79,437,349 |
| [`ctfd-dabadaba-scrawl-1.0.9-win-x64-setup.exe`](https://github.com/PoloTheFirst/ctfd-dabadaba-scrawl/releases/download/v1.0.9/ctfd-dabadaba-scrawl-1.0.9-win-x64-setup.exe) | 31,042,364 |
| [`ctfd-dabadaba-scrawl-1.0.9-win-x64.msi`](https://github.com/PoloTheFirst/ctfd-dabadaba-scrawl/releases/download/v1.0.9/ctfd-dabadaba-scrawl-1.0.9-win-x64.msi) | 34,783,409 |
| [`ctfd-dabadaba-scrawl-1.0.9-windows-x64-portable.zip`](https://github.com/PoloTheFirst/ctfd-dabadaba-scrawl/releases/download/v1.0.9/ctfd-dabadaba-scrawl-1.0.9-windows-x64-portable.zip) | 44,782,673 |
| [`ctfd_dabadaba_scrawl-1.0.9-py3-none-any.whl`](https://github.com/PoloTheFirst/ctfd-dabadaba-scrawl/releases/download/v1.0.9/ctfd_dabadaba_scrawl-1.0.9-py3-none-any.whl) | 65,782 |
| [`ctfd_dabadaba_scrawl-1.0.9.tar.gz`](https://github.com/PoloTheFirst/ctfd-dabadaba-scrawl/releases/download/v1.0.9/ctfd_dabadaba_scrawl-1.0.9.tar.gz) | 420,610 |
| [`SHA256SUMS`](https://github.com/PoloTheFirst/ctfd-dabadaba-scrawl/releases/download/v1.0.9/SHA256SUMS) | 874 |

## Project records

[Working notes](../CHANGELOG.md) · [Version history](VERSIONS.md)

<details>
<summary>Earlier reviews, test scope and outstanding work</summary>

Reviewed 2026-12-30 (Asia/Hong_Kong).

### Source preview 1.0.10-dev.1 · Unreleased as stable

Build 1000901. Competition and Destination sit side by side. The action bar stays available above the resizable results table and activity log. [Published v1.0.9](history/v1.0.9/CHANGELOG.md). [Source preview](https://github.com/PoloTheFirst/ctfd-dabadaba-scrawl/releases/tag/v1.0.10-dev.1).

### Release source

v1.0.9 · Build 1000900. Scrawl remembers the competition, folder name and destination. Reopening the app restores those fields in incremental mode and waits for you to start.

### Previous release

1.0.8 / 1000800. Desktop UI displays 7-digit internal version code alongside semver.

### Cross-platform tests

Passed 91 pytest tests and ruff lint checks across Linux and windows-latest.

### Cross-platform packages

Arch .pkg.tar.zst (makepkg/namcap), Debian .deb & RPM .rpm (PyInstaller + nFPM), Windows Inno .exe, WiX 5.0.2 .msi, Windows Portable .zip, wheel/sdist, and SHA256SUMS for v1.0.6.

### Next steps

1. Test restart, invalid settings, private input handling, portable storage and the offscreen window.
2. Check the release title, tagged source, notes and download list against GitHub.

</details>
