## v1.0.10-dev.1 (2026-12-30)

# Set up an export and follow its progress

Source preview for local evaluation. Competition and Destination sit side by side. The action bar stays available above the resizable results table and activity log.

Release details
---------------

### Added

- [Original v1.0.9 release notes](docs/history/v1.0.9/CHANGELOG.md) are available in the history directory.

### Changed

- Competition and Destination sit side by side. The action bar stays available above the resizable results table and activity log.
- The archive indexes show versions and build codes together.

### Fixed

- Only stable tags trigger automatic installer publication. Source previews leave the stable downloads in place.
- Aligned the two columns and action buttons. Setup now wraps long folder names and keeps navigation within reach in a small window.
- Keyboard navigation scrolls the full control into view, even when a small part of its border is clipped.
- Restored the theme picker arrow and kept field previews readable at larger display scales.
- The version display plan and the packaging request now have matching index entries.

### Removed

- No application features were removed.

### Tests

- Check the 960 × 640 and 1280 × 800 layouts in both themes, then restore and forget a draft. Test cancellation and credential redaction against the local fixtures.
- Check archive membership, status, build codes and the original file digests.

### Verified

- All 126 offline tests passed. Checked layout and controls in both themes at 100%, 125%, 150% and 200% scaling.
- The v1.0.9 changelog matches the tagged file byte for byte.

### Known limitations

- This preview contains source files only. The installation guide still covers v1.0.9.

**Version code/name: 1000901 / 1.0.10-dev.1.**
