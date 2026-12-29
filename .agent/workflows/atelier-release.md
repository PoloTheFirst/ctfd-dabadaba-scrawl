---
description: Verify the release and record a local checkpoint.
---

# /atelier-release

Run the project checks, `atelier-daemon scan-secrets --all`, `atelierctl lint --repo .` and `atelierctl governance audit --repo .`.
Require exit 0 and record evidence with `atelierctl project sync --repo . --status 'Verified status'`.
Obtain explicit approval before pushing, creating a release or syncing another repository.

Run `atelierctl doctor`, `atelierctl lint --all` and `atelierctl lint --security`.

For Cockpit itself, verify the current manifest, skill set, token projections and service profile with `python3 tools/project_tokens.py --check` and `atelierctl governance audit --repo .`.
Verify both profiles with `atelierctl header render` and compare `atelierctl modules status` to the registered inventory. Exercise the Rust snapshots and IPC tests.
Refresh changed guide scenes and run `python3 tools/check_ui_fields.py`, `python3 tools/check_user_guide.py`, `python3 tools/check_contrast.py` and `node tools/check-blueprint-diagrams.mjs`. Exit on missing controls, stale capture evidence or broken diagrams.
Never mutate external services without explicit per-action approval.

## Verify documentation and design

For schema v2 run `atelierctl fleet verify --repo . --json`. Confirm a matching version code and release heading, check signed-off documentation and review the scoped icon and Material 3 Expressive checks. Keep independent components on their own declared track. Missing evidence prevents confirmation. A handoff preview authorizes no changes.

## Check the first release

Follow **First software release** in the shared `DEVELOPMENT_WORKFLOW_FORM.md` before proposing a tag or channel. If the project has never published software, its first release must be `v1.0.0`. Keep previews local until then. Preserve existing release history.

## Record the owner's target

Before changing a completed stable version or advancing to a patch, check the existing release list. On an updated daemon, open a new local review with `atelierctl release review --project "$project" --tag "$tag" --event complete` or use `--event next-patch`. The selected tag or committed candidate must match the intended source and changelog. A review records no publication authority. Preserve a prior decision and its original commit. Convert an open review to the intended channel using its current revision. A release decision never substitutes for verified target evidence.

Use `atelierctl fleet verify --repo . --level tested --json` before publication and `--level delivered` after deployment. A successful `--level declared` result covers metadata only. Older clients without these checks cannot attest target readiness.


Read `atelierctl release list` before advancing the working version. Check the intended repository, registered edition, full commit and actual local tag. Keep earlier decisions visible. An owner-selected forward stable patch is complete only when its release has been verified as Latest. A new version, successful package build, local tag or clean remote history cannot close an older target.

1. Run `atelierctl release-audit --remote --compare --repo . --format json` in the trusted checkout. This read-only comparison includes reachable tags, their GitHub targets, the committed candidate, publication status and Latest. Check any mismatch against the two continuity audits below. A candidate can legitimately await its own tag. Hold unrelated gaps.
2. When the owner selects the next stable version, run `atelierctl release track --project "$project" --tag "$tag" --intent forward` using the reviewed project ID and tag. This pins the commit and notes locally. For an older release use `backfill` after checking the newer Latest. Use `prerelease` for a preview, `defer` to keep work open or `local_only` for a deliberate local build. Neither the stored decision nor this workflow authorizes external changes.
3. Supply the exact download set using `--assets-json "$(cat reviewed-assets.json)"`. Each key is an asset filename and each value is the lowercase SHA-256 of the approved file. Use `{}` only when a release has no downloads. For an existing decision include `--revision` with its current number from `atelierctl release list`. Never take comparison hashes from the upload being verified.
4. Run `atelierctl release compare --project "$project" --remote` before resuming. If the working tree has moved on, use the stored commit and original notes. Review changed targets and missing permissions. Keep unknown or deferred work pending.

## Mandatory pre-release and post-release continuity gate

1. **Before tagging**, run `atelierctl release-audit --repo .` and `atelierctl lint --repo .` offline. Compare stable `CHANGELOG.md` headings with local Git tags. Verify the `v1.0.0` baseline, each subsequent major and minor baseline, and intervening patch numbers. Only the declared current candidate may await its tag. Never skip a gap to ship the next patch. Compare tag dates in numeric version order. Investigate every `tag_timestamp_inversion` before publication.
2. **Before creating the tag**, run `atelierctl release-audit --remote --repo .` with authenticated GitHub access. For automation use `atelierctl release-audit --remote --repo . --format json`. Confirm repository identity and require complete evidence and exit 0. Compare the changelog, Git tags and GitHub Releases. Each pushed stable tag needs a published stable release, an exact tag title and a byte-for-byte match to its non-empty notes. Only the highest published stable version may hold Latest.
3. **Resolve gaps first.** Inspect the canonical history and exact `CHANGELOG.md` section at HEAD or the tag. Hold unreachable targets and missing notes for human review. A historical tag requires explicit approval, an unambiguous commit and verbatim notes. Never move a tag to another commit, delete a tag or release, or invent notes. For every approved historical annotated tag set `GIT_COMMITTER_DATE="$(git show -s --format=%cI <commit>)"` on the `git tag -a` command. A timestamp repair to a published tag requires separate explicit authorization. Verify the old object ID, unchanged target, message and release assets and use an exact ref lease. Preserve signed tags. Only a human may approve a specific unrecoverable missing number below an existing published release. Record `version`, `reason` and `approved_by: human` in `governance.historical_sequence_waivers` in `atelier.yaml`. Never waive a new skip or a mismatch involving an existing tag or notes.
4. **Stop before remote writes.** Obtain explicit owner approval for the exact repository, commit, named refs, channel, release and reviewed asset set. Recheck identities before each approved action. Never push every tag, replay a timed-out write, or overwrite a newer Latest.
5. **Publish the approved release.** Check the remote tag's peeled commit first. If the release does not exist, prepare it with [GitHub CLI create](https://cli.github.com/manual/gh_release_create), specifying `--repo "$repository"`, `--verify-tag`, `--draft`, `--title "$tag"`, the original `--notes-file` and reviewed downloads. Reuse an existing matching draft. Recheck the draft and asset inventory before publishing. For the newest stable forward patch explicitly choose `gh release edit "$tag" --repo "$repository" --draft=false --latest`. If only the pointer is wrong, use [GitHub CLI edit](https://cli.github.com/manual/gh_release_edit) with `--latest` on the existing release after approval.
6. **Preserve newer releases.** Publish an approved older backfill with `--draft=false --latest=false`. An intended prerelease uses `--prerelease --latest=false`. Keep experimental tags local. If another stable appeared or the selected object changed, stop and reassess. Never replace a released download silently.
7. **Verify after publication.** Re-read the remote tag, release by tag and actual Latest. Download the release files and compare their hashes with the approved manifest. Run `atelierctl release-audit --remote --repo .` and `atelierctl lint --repo . --published` at the tagged commit. Require both to exit 0. Run `atelierctl release verify --project "$project" --tag "$tag" --remote`. Require a verified receipt for this target and confirm the expected pointer. After a timeout, refresh reads and leave the item pending until the evidence agrees. Record a factual checkpoint with `atelierctl project sync`.

Use `atelierctl release-audit --remote --github OWNER/REPO` to check a named remote. For inventory evidence run `atelierctl modules status --remote --repo . --format json` or omit `--repo .` for the registered fleet. Local `atelierctl modules status` does not verify GitHub history.
