## v1.0.9 (2026-12-24)

# Resume the last export form

Scrawl remembers the competition, folder name and destination. Reopening the app restores those fields in incremental mode and waits for you to start.

Release details
---------------

### Added

- Forget inputs clears the local draft without removing any saved keyring entries.

### Changed

- The export form stays beside progress, the challenge list and the activity log.

### Fixed

- The release guide and current source now point to the same version.

### Removed

- No user data or supported commands were removed.

### Tests

- Test restart, invalid settings, private input handling, portable storage and the offscreen window.

### Verified

- The version registry, source manifests and build code identify v1.0.9.

### Known limitations

- A saved form excludes API keys, URL queries, fragments and overwrite mode. The OS keyring remains optional.

**Version code/name: 1000900 / 1.0.9.**
