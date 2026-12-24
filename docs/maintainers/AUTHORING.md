<p align="center"><img src="../ui/ctfd-dabadaba-scrawl-logo.png" width="44" height="44" alt="Manuscript with an export arrow"></p>

<h1 align="center">Authoring an archive record</h1>

<p align="center"><a href="../../README.md">CTFd Dabadaba Scrawl</a> · <a href="../README.md">Guides</a> · <a href="README.md">Maintainers</a> · <a href="../STATUS.md">Release guide</a></p>

Choose the authorable version in `docs/_meta/versions.json` and a category from its `documentCategories`. From the repository root in a POSIX shell, use the record creator. Replace the version, title and request with the actual task.

```sh
python3 tools/docs/new-document.py --version "$(cat version.txt)" --category release \
  --kind report --topic release-verification --title "Release verification" \
  --request "Record the results of this release's checks"
```

For Android, use the version in `gradle/android-version.txt`. The generator writes 18 JSON-valued metadata fields between two `---` lines and the exact headings for the requested kind. Keep its dated filename, version, identity and creation time. Add evidence to the body and update `updated_at` using ISO 8601 with offset +08:00. Valid states are `draft`, `ready-for-review`, `final` and `blocked`.

Finish the template before setting a record to final or blocked. Refresh and check the catalog to freeze the digest. To correct a frozen record, pass `--supersedes` with the repository-relative path and the same version, category, area, topic and kind. The creator increments the revision and retains the creation time. Preserve all artifacts cited by historical evidence.
