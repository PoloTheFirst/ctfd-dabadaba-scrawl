<p align="center"><img src="../ui/ctfd-dabadaba-scrawl-logo.png" width="44" height="44" alt="Manuscript with an export arrow"></p>

<h1 align="center">Version identity</h1>

<p align="center"><a href="../../README.md">CTFd Dabadaba Scrawl</a> · <a href="../README.md">Guides</a> · <a href="README.md">Maintainers</a> · <a href="../STATUS.md">Release guide</a></p>

Keep the release name in `version.txt` or the existing Android source `gradle/android-version.txt`. Use `M.m.p` or `M.m.p-dev.N`, with no leading zeroes. Major accepts 0–2099, minor and patch accept 0–98, and N accepts 1–99.

Calculate the integer as `major * 1000000 + minor * 10000 + patch * 100`. For a development build add `N - 100`. Codes must be positive. For example, `1.4.1-dev.1` resolves to `1040001`, and `1.4.1` resolves to `1040100`.

From the repository root in a POSIX shell:

```sh
python3 tools/version_code.py --json
python3 tools/version_code.py --check
```

Update ecosystem manifests, the current entry in `docs/_meta/versions.json` and the changelog footer together. Historical evidence can retain an unknown code as JSON null. Use the complete version name in the tag, registry and release notes.
