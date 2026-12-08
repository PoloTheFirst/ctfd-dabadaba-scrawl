# Security Policy

## Supported Versions

| Version | Version Code | Supported |
| :--- | :--- | :--- |
| `v1.0.x` | `1000000`+ | Yes |

## Credential & Data Handling Guarantees

- **API Keys Stay In-Memory by Default:** CTFd API keys entered in the desktop UI are held in memory only for the active crawl session and are never written to `.env` files, plaintext configuration files, logs, or exception tracebacks.
- **Opt-In OS Keyring Only:** Users may optionally store a CTFd API key in their system's Secret Service / KWallet keyring; if no keyring backend is available, the application falls back safely to memory-only mode.
- **Cross-Origin Auth Stripping:** When a CTFd instance redirects attachment downloads (`/files/...`) to a different origin (such as external object storage), the `Authorization` header is automatically stripped.
- **Symlink & Path Traversal Protection:** Challenge/category names pass through bijective cross-platform transliteration, and file writes refuse to follow symlinks inside output directories.

## Reporting a Vulnerability

Please report security issues privately via GitHub Security Advisories on `PoloTheFirst/ctfd-dabadaba-scrawl` rather than opening a public issue.

Include:
1. Affected version (`version.txt` / tag) and OS environment.
2. Minimal reproduction steps using synthetic fixtures (never include live CTF credentials or real tokens).
3. Potential impact and suggested remediation, if known.
