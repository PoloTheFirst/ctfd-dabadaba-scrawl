<p align="center"><img src="../ui/ctfd-dabadaba-scrawl-logo.png" width="44" height="44" alt="Manuscript with an export arrow"></p>

<h1 align="center">Changelog guidelines</h1>

<p align="center"><a href="../../README.md">CTFd Dabadaba Scrawl</a> · <a href="../README.md">Guides</a> · <a href="README.md">Maintainers</a> · <a href="../STATUS.md">Release guide</a></p>

Keep one release in the root changelog. Record earlier releases in Git tags, release pages and the documentation archive. Use only shipped changes and observed verification results. The first heading names the configured release and its date. Leave a blank line, add a technical headline, then write a conclusion describing the outcome.

```markdown
## v1.4.1 (2026-12-06)

# Documentation release checks

The repository now verifies its release identity against its documentation registry.

Release details
---------------

### Added

- Added a release identity check.

### Changed

- None.

### Fixed

- None.

### Removed

- None.

### Tests

- Record the test commands and observed results.

### Verified

- Record the environment and independent checks.

### Known limitations

- Record unverified environments or known issues.

**Version code/name: 1040100 / 1.4.1.**
```

Include at least one bullet under each of the seven headings in that order. Use `- None.` when the section is empty. Use the full version name for a development release. The GitHub release title is exactly its tag and its body is the root changelog verbatim.

## Preparing the next version

1. Check the previous release and all open decisions before changing the version. Keep the original commit, notes and download hashes together.
2. Archive the previous root changelog at its versioned path only after checking the exact published bytes. Keep corrections in the new notes. Leave an unresolved mismatch visible.
3. Keep the single dated version heading. Follow the headline and outcome paragraph with the underlined level-two heading shown above. This gives all seven sections a parent while preserving the single version marker.
4. Check the rendered README, the documentation index, the version registry and each local link. Separate the working version from the published download. Mark development builds as unreleased.
5. Run the native tests, documentation checks and Markdown lint. A published-file exception must identify a single file, rule, reason and approval. Never copy it to the current changelog.
6. Verify the release page and its downloads after authorized publication. Record the installed or deployed revision separately.
