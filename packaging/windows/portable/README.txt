CTFd Dabadaba Scrawl — Windows Portable Edition
==================================================

This folder contains a strictly portable build of CTFd Dabadaba Scrawl.

How Portable Isolation Works
----------------------------
* The adjacent `portable.flag` file switches the application into Portable Mode
  before any OS user profile directories are touched.
* Preferences (`config\config.json`), optional logs (`logs\`), and default
  archives (`archives\`) stay strictly inside this folder.
* Zero Windows Registry (`HKCU` / `HKLM`) entries and zero `%APPDATA%` /
  `%LOCALAPPDATA%` files are written.
* Opt-in OS Keyring / Windows Credential Manager saving is disabled in
  Portable Mode so API keys remain strictly in RAM during a crawl session.

Removal & Reset
---------------
* To uninstall completely, close the application and delete this folder.
* To wipe portable preferences/logs while keeping downloaded archives,
  run `reset.cmd`.
