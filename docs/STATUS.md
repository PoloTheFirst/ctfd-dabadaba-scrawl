<h1 align="center">CTFd Dabadaba Scrawl · Release guide</h1>

<p align="center"><a href="../README.md">Home</a> · <a href="README.md">Guides</a> · <a href="VERSIONS.md">Versions</a> · <a href="FILE_INDEX.md">Files</a></p>

[GitHub Latest · v1.0.8](https://github.com/PoloTheFirst/ctfd-dabadaba-scrawl/releases/tag/v1.0.8) · [Source 1.0.9-dev.1](../README.md)

## v1.0.8

The desktop window shows the seven-digit build code. Linux and Windows downloads are on the same release page.

[Release notes and downloads](https://github.com/PoloTheFirst/ctfd-dabadaba-scrawl/releases/tag/v1.0.8) · [Tagged files](https://github.com/PoloTheFirst/ctfd-dabadaba-scrawl/tree/v1.0.8) · [Commit `373af4b8`](https://github.com/PoloTheFirst/ctfd-dabadaba-scrawl/commit/373af4b8dbfdaaf5d8a53de64882e3fc0ccd499a)

## Getting started

1. Pick the package for your operating system and verify its checksum.
2. Choose an empty output folder for a permitted event export.
3. Check the resulting index and filenames before sharing any material.

Keep a previous export intact until the new one has been checked. Use a fresh directory if an export stops early.

Source **1.0.9-dev.1** · Build **1000801**

Unreleased source changes are tracked separately from GitHub Latest. Use the tagged files above to reproduce v1.0.8.

## Downloads

| Attached file | Bytes |
| --- | ---: |
| [`ctfd-dabadaba-scrawl-1.0.8-1-any.pkg.tar.zst`](https://github.com/PoloTheFirst/ctfd-dabadaba-scrawl/releases/download/v1.0.8/ctfd-dabadaba-scrawl-1.0.8-1-any.pkg.tar.zst) | 540,004 |
| [`ctfd-dabadaba-scrawl-1.0.8-linux-amd64.deb`](https://github.com/PoloTheFirst/ctfd-dabadaba-scrawl/releases/download/v1.0.8/ctfd-dabadaba-scrawl-1.0.8-linux-amd64.deb) | 77,632,182 |
| [`ctfd-dabadaba-scrawl-1.0.8-linux-x86_64.rpm`](https://github.com/PoloTheFirst/ctfd-dabadaba-scrawl/releases/download/v1.0.8/ctfd-dabadaba-scrawl-1.0.8-linux-x86_64.rpm) | 80,118,798 |
| [`ctfd-dabadaba-scrawl-1.0.8-win-x64-setup.exe`](https://github.com/PoloTheFirst/ctfd-dabadaba-scrawl/releases/download/v1.0.8/ctfd-dabadaba-scrawl-1.0.8-win-x64-setup.exe) | 31,721,652 |
| [`ctfd-dabadaba-scrawl-1.0.8-win-x64.msi`](https://github.com/PoloTheFirst/ctfd-dabadaba-scrawl/releases/download/v1.0.8/ctfd-dabadaba-scrawl-1.0.8-win-x64.msi) | 35,295,409 |
| [`ctfd-dabadaba-scrawl-1.0.8-windows-x64-portable.zip`](https://github.com/PoloTheFirst/ctfd-dabadaba-scrawl/releases/download/v1.0.8/ctfd-dabadaba-scrawl-1.0.8-windows-x64-portable.zip) | 45,162,394 |
| [`ctfd_dabadaba_scrawl-1.0.8-py3-none-any.whl`](https://github.com/PoloTheFirst/ctfd-dabadaba-scrawl/releases/download/v1.0.8/ctfd_dabadaba_scrawl-1.0.8-py3-none-any.whl) | 307,245 |
| [`ctfd_dabadaba_scrawl-1.0.8.tar.gz`](https://github.com/PoloTheFirst/ctfd-dabadaba-scrawl/releases/download/v1.0.8/ctfd_dabadaba_scrawl-1.0.8.tar.gz) | 822,243 |
| [`SHA256SUMS`](https://github.com/PoloTheFirst/ctfd-dabadaba-scrawl/releases/download/v1.0.8/SHA256SUMS) | 890 |

## Project records

[Working notes](../CHANGELOG.md) · [Version history](VERSIONS.md)

<details>
<summary>Earlier reviews, test scope and outstanding work</summary>

Reviewed 2026-12-24 (Asia/Hong_Kong).

### Unreleased 1.0.9-dev.1

Build 1000801 tracks development. See the [v1.0.8 archive](history/v1.0.8/CHANGELOG.md) for the published notes.

### Release identity

1.0.8 / 1000800. Desktop UI displays 7-digit internal version code alongside semver.

### Cross-platform tests

Passed 91 pytest tests and ruff lint checks across Linux and windows-latest.

### Cross-platform packages

Arch .pkg.tar.zst (makepkg/namcap), Debian .deb & RPM .rpm (PyInstaller + nFPM), Windows Inno .exe, WiX 5.0.2 .msi, Windows Portable .zip, wheel/sdist, and SHA256SUMS for v1.0.6.

### Next steps

1. Verify the current target before selecting a release.

</details>
