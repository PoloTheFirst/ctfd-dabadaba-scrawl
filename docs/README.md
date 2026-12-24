<h1 align="center">CTFd Dabadaba Scrawl · Guides</h1>

<p align="center"><a href="../README.md">Home</a> · <a href="STATUS.md">Release guide</a> · <a href="VERSIONS.md">Versions</a> · <a href="FILE_INDEX.md">Files</a></p>

[GitHub Latest · v1.0.9](https://github.com/PoloTheFirst/ctfd-dabadaba-scrawl/releases/tag/v1.0.9) · [Source 1.0.10-dev.1](../README.md)

## Start here

| Task | Guide |
| --- | --- |
| Choose an output folder | [Export layout](ARCHITECTURE.md) |
| Recognize a file later | [Filename rules](TRANSLITERATION.md) |
| Report a privacy issue | [Security](../SECURITY.md) |
| Find the published files | [Release guide](STATUS.md) |
| Review the working version | [Changelog](../CHANGELOG.md) |
| Compare releases | [Version map](VERSIONS.md) |
| Find a file | [File index](FILE_INDEX.md) |

## Reference

<details>
<summary>Governance</summary>

- [.github/PULL_REQUEST_TEMPLATE.md](../.github/PULL_REQUEST_TEMPLATE.md)
- [AGENTS.md](../AGENTS.md)
- [SECURITY.md](../SECURITY.md)
- [docs/ATELIER_STATUS.md](ATELIER_STATUS.md)
- [docs/maintainers/AUTHORING.md](maintainers/AUTHORING.md)
- [docs/maintainers/CHANGELOG_GUIDELINES.md](maintainers/CHANGELOG_GUIDELINES.md)
- [docs/maintainers/README.md](maintainers/README.md)
- [docs/maintainers/TEMPLATES.md](maintainers/TEMPLATES.md)
- [docs/maintainers/VERSIONING.md](maintainers/VERSIONING.md)
- [docs/maintainers/WORKFLOW.md](maintainers/WORKFLOW.md)
- [docs/maintainers/templates/guide.md](maintainers/templates/guide.md)
- [docs/maintainers/templates/handoff.md](maintainers/templates/handoff.md)
- [docs/maintainers/templates/prompt.md](maintainers/templates/prompt.md)
- [docs/maintainers/templates/report.md](maintainers/templates/report.md)
- [docs/prompts/v1.0.10-dev.1/INDEX.md](prompts/v1.0.10-dev.1/INDEX.md)
- [docs/prompts/v1.0.9/INDEX.md](prompts/v1.0.9/INDEX.md)

</details>

<details>
<summary>Module context</summary>

- [.agent/rules/atelier-standards.md](../.agent/rules/atelier-standards.md)
- [.agent/workflows/atelier-audit.md](../.agent/workflows/atelier-audit.md)
- [.agent/workflows/atelier-plan.md](../.agent/workflows/atelier-plan.md)
- [.agent/workflows/atelier-release.md](../.agent/workflows/atelier-release.md)
- [.dsh/atelier-preamble.md](../.dsh/atelier-preamble.md)
- [branding/README.md](../branding/README.md)

</details>

<details>
<summary>Policy and release</summary>

- [CHANGELOG.md](../CHANGELOG.md)

</details>

<details>
<summary>Reference</summary>

- [docs/ARCHITECTURE.md](ARCHITECTURE.md)
- [docs/TRANSLITERATION.md](TRANSLITERATION.md)
- [docs/adr/0001-record-architecture-decisions.md](adr/0001-record-architecture-decisions.md)
- [docs/plans/INDEX.md](plans/INDEX.md)
- [docs/plans/v1.0.7/01-release-checks.md](plans/v1.0.7/01-release-checks.md)
- [docs/plans/v1.0.7/INDEX.md](plans/v1.0.7/INDEX.md)
- [docs/plans/v1.0.8/01-v1-0-8-version-code-ui-plan.md](plans/v1.0.8/01-v1-0-8-version-code-ui-plan.md)
- [docs/plans/v1.0.8/INDEX.md](plans/v1.0.8/INDEX.md)
- [docs/prompts/INDEX.md](prompts/INDEX.md)
- [docs/prompts/v1.0.0/INDEX.md](prompts/v1.0.0/INDEX.md)
- [docs/prompts/v1.0.0/PLAN_packaging_v1.0.0.md](prompts/v1.0.0/PLAN_packaging_v1.0.0.md)
- [docs/prompts/v1.0.7/01-governance-sync-prompt.md](prompts/v1.0.7/01-governance-sync-prompt.md)
- [docs/prompts/v1.0.7/02-polyglot-governance-prompt.md](prompts/v1.0.7/02-polyglot-governance-prompt.md)
- [docs/prompts/v1.0.7/INDEX.md](prompts/v1.0.7/INDEX.md)
- [docs/prompts/v1.0.8/01-v1-0-8-version-code-ui-prompt.md](prompts/v1.0.8/01-v1-0-8-version-code-ui-prompt.md)
- [docs/prompts/v1.0.8/INDEX.md](prompts/v1.0.8/INDEX.md)
- [docs/prompts/v1.0.9-dev.1/01-development-checkpoint.md](prompts/v1.0.9-dev.1/01-development-checkpoint.md)
- [docs/prompts/v1.0.9-dev.1/INDEX.md](prompts/v1.0.9-dev.1/INDEX.md)

</details>

<details>
<summary>Usage</summary>

- [README.md](../README.md)

</details>

## Maintain the guides

Update the release record in `docs/_meta/reader.json` after verifying GitHub Latest. Run `python3 tools/docs/manage.py refresh` and then `python3 tools/docs/manage.py check`. The catalog tracks files in Git. Stage new guides before refreshing it.

Use the stable tag alone as the release title. Put the project name and summary in the body. Check a proposed title first, then check the actual GitHub record after publication.

```sh
python3 tools/docs/release_title.py --tag v1.0.9 --title v1.0.9
gh api repos/{owner}/{repo}/releases/latest | python3 tools/docs/release_title.py --json
```
