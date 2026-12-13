## v1.0.7 (2026-12-12)

# Check release records for CTFd Dabadaba Scrawl

The native package definitions, Python version constants and release tests now use the same version code and name.

### Added

- Added CI checks with Ruff, mypy and Taplo, plus ShellCheck and shfmt for shell scripts.
- Added regression tests for version codes, the active release and SHA-256 prompt verification.

### Changed

- Checked the Linux packaging scripts with ShellCheck and made checksum handling explicit.
- Applied the shared project blueprint and updated the agent instructions for the lint and governance checks.

### Fixed

- Keep manual package runs in draft mode and verify the version tag before publishing packages.
- Made missing prompt records and inconsistent release identifiers fail the local release checks.

### Removed

- Archived the previous changelog at `docs/history/app/v1.0.6/release/reports/previous-changelog.txt`.

### Tests

- Check Python with `ruff check`, `ruff format --check` and mypy. Validate TOML with `taplo fmt --check`.
- Run ShellCheck, `bash -n` and `shfmt -i 2 -ci -d` on the tracked scripts.
- Run `python3 -m unittest discover -s tools -p test_release.py -v` and `python3 tools/docs/manage.py check`.

### Verified

- The archived notes preserve the previous changelog bytes. The release registry pairs 1.0.7 with 1000700.

### Known limitations

- Local checks cover the checkout. Published tags, release notes and remote CI require separate verification.

**Version code/name: 1000700 / 1.0.7.**
