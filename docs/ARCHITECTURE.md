<p align="center"><img src="ui/ctfd-dabadaba-scrawl-logo.png" width="44" height="44" alt="Manuscript with an export arrow"></p>

<h1 align="center">Architecture Blueprint — CTFd Dabadaba Scrawl</h1>

<p align="center"><a href="../README.md">CTFd Dabadaba Scrawl</a> · <a href="README.md">Guides</a> · <a href="STATUS.md">Release guide</a> · <a href="VERSIONS.md">Versions</a></p>

## System Overview

**CTFd Dabadaba Scrawl** is a lean Linux desktop utility built with **Python 3 (`>=3.11`)**, **PySide6-Essentials (Qt 6 Widgets)**, **httpx**, and Python's standard library (`tarfile`, `gzip`, `hashlib`, `threading`). It archives unlocked challenges, hints, metadata, and native attachments from any CTFd REST API v1 instance into a deterministic, cross-platform directory hierarchy.

### Resume an export form

Scrawl keeps the last competition base URL, folder name and destination in `last-export.json` in its settings folder. It strips credentials, query parameters and fragments. A restored form starts in **Incremental sync** and waits for **Start Crawl**. If the destination is unavailable, select another folder.

**Forget inputs** clears this file and resets the form. **Clear Saved** manages the separate operating system keyring entry. Neither action deletes exported files.

### Module Boundaries

- `src/ctfd_scrawl/transliteration.py` — Pure, mathematically bijective cross-platform path component encoder/decoder (`decode_bijective(encode_bijective(s)) == s`) plus UTF-8 `240`-byte hash-suffixed truncation guard. See [TRANSLITERATION.md](TRANSLITERATION.md).
- `src/ctfd_scrawl/discord_compat.py` — Collision-free Discord attachment filename sanitizer, channel/thread name formatters (`<= 100` chars), and Markdown control-character escaper.
- `src/ctfd_scrawl/ctfd_client.py` — CTFd API v1 client handling URL normalization, `Authorization: Token` requests, pagination, `302 /login` auth detection, `403` teamless-account guidance, `429 Retry-After` exponential backoff, cross-origin redirect header stripping, and secret redaction.
- `src/ctfd_scrawl/archiver.py` — Dual magic-byte + file-extension compression detection, keep-as-is storage for already-compressed files, deterministic gzipped tar bundling (`<Sanitized_Challenge_Name>.tar.gz`, `mtime=0`) for uncompressed attachments, collision disambiguation (`_files.tar.gz`), and external URL extraction.
- `src/ctfd_scrawl/markdown_gen.py` — Root competition index and per-challenge `README.md` renderer. Explicitly excludes likes, upvotes/downvotes, ratings, and solve counts (`solves`).
- `src/ctfd_scrawl/crawler.py` — Orchestrates safe incremental sync vs. clean overwrite with cooperative `threading.Event` cancellation, symlink rejection, atomic `os.replace()` file writes, and NTFS case-insensitive collision handling.
- `src/ctfd_scrawl/paths.py` — Runtime path resolver enforcing `--portable` / adjacent `portable.flag` isolation (refusing silent OS AppData fallback on read-only media) vs. XDG / Windows `%APPDATA%` defaults and atomic JSON preference storage.
- `src/ctfd_scrawl/secrets.py` — Keeps API keys in memory by default with optional OS Secret Service / KWallet storage via `keyring` (disabled in Portable mode) and graceful fallback when no daemon is present.
- `src/ctfd_scrawl/gui/` — Atelier Sophie dual-theme (`Parchment` light / `Mahogany` dark / `System`) PySide6 window consuming W3C DTCG `design/tokens.json`, a skippable 3-step First-Run Setup Wizard (`first_run.py`), background `QThread` crawling, and native `xdg-desktop-portal` folder dialogs.
- `packaging/` — Non-interactive Linux packaging specs (`arch/PKGBUILD`, `linux/nfpm.yaml` + guarded scripts) and Windows CI definitions (`windows/ctfd-scrawl.spec`, `inno/setup.iss`, `wix/{Package,Dialogs}.wxs`, `portable/`), driven from single-source `version.txt` via `packaging/scripts/`.

<p align="center"><a href="ui/export-dark.png"><img src="ui/export-dark.png" width="760" alt="Scrawl export window showing a sample destination and the archived items list"></a></p>

<p align="center"><em>The example folder is Demo. Archived Challenges lists the files written to that folder.</em></p>

### Output Layout

```text
<Stored Path>/<Folder Name>/
├── README.md
└── <category_lowercase>/
    └── <Sanitized_Challenge_Name>/
        ├── README.md
        └── <attachments or <Sanitized_Challenge_Name>.tar.gz>
```

## Trust & Data Boundaries

1. **Untrusted Remote Responses:** Every challenge title, category, description, hint, and attachment filename returned by a CTFd server is treated as untrusted input. All filesystem path components pass through `safe_path_component()`, and file writes refuse to follow symlinks inside output directories.
2. **Credential Isolation:** CTFd API keys are passed only to same-origin API and `/files/` requests. Cross-origin attachment redirects automatically strip `Authorization`. A redaction filter scrubs the active API key from all log lines, status banners, and exception messages.
3. **No Disk Persistence of Secrets by Default:** Plaintext configuration files, `.env` files, and logs never store API keys. Keyring persistence is strictly opt-in via the OS Secret Service / KWallet backend.
4. **Deterministic Negative Constraints:** Social/scoring counters (`solves`, `likes`, `upvotes`, `downvotes`, `ratings`) are ignored during parsing and verified absent from all generated `README.md` outputs by automated tests.
