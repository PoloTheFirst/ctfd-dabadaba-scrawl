<p align="center"><img src="../ui/ctfd-dabadaba-scrawl-logo.png" width="44" height="44" alt="Manuscript with an export arrow"></p>

<h1 align="center">ADR 0001: Desktop Stack and Bijective Transliteration Policy</h1>

<p align="center"><a href="../../README.md">CTFd Dabadaba Scrawl</a> · <a href="../README.md">Guides</a> · <a href="../ARCHITECTURE.md">Architecture</a> · <a href="../VERSIONS.md">Versions</a></p>

**Status:** accepted

## Context

CTFd Dabadaba Scrawl targets CachyOS rolling-release Linux (KDE Plasma 6 / GNOME Wayland) as a public MIT desktop utility that archives CTFd API v1 competitions cleanly across Linux, Windows, and Discord without losing characters or breaking CI determinism.

## Decision

1. Use **Python 3 (`>=3.11`) + `PySide6-Essentials` (Qt 6 Widgets) + `httpx` + stdlib `tarfile`/`gzip`**, locked via `uv` (`uv.lock`), rather than compiling native PyGObject bindings or bundling a dual Rust/Node WebKitGTK Tauri runtime.
2. Load Atelier Sophie Parchment/Mahogany styling directly from W3C DTCG `design/tokens.json` with WCAG 2.1 AA contrast verification.
3. Implement a strictly bijective (`decode_bijective(encode_bijective(s)) == s`) cross-platform path component transliteration module with `␛` (`U+241B`) escaping, fullwidth forbidden-character substitutes, trailing dot/space protection, Windows reserved device-name prefixing (`␛W`), and deterministic `240`-byte UTF-8 hash truncation.

## Consequences

- Minimal dependency churn on rolling Linux distributions and zero GPU/DMA-BUF WebKitGTK fragility.
- Native Wayland `xdg-desktop-portal` folder pickers (`QFileDialog`) and taskbar identity (`QGuiApplication.setDesktopFileName`) alongside zero-compositor headless layout tests (`QT_QPA_PLATFORM=offscreen`).
- Every archived path component under `<= 240` UTF-8 bytes is mathematically reversible without silent character stripping or Windows NTFS collisions.
