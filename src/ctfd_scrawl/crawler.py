"""End-to-end CTFd crawl orchestrator (incremental sync vs. clean overwrite)."""

from __future__ import annotations

import datetime as dt
import os
import shutil
import tempfile
import threading
from collections.abc import Callable
from pathlib import Path

from .archiver import (
    atomic_write_text,
    choose_bundle_filename,
    create_deterministic_tar_gz,
    disambiguate_filename,
    ensure_not_symlink,
    extract_external_links,
    has_compressed_extension,
    has_compressed_magic,
    is_already_compressed,
    sha256_file,
    tar_gz_contains_members,
)
from .ctfd_client import (
    CrawlCancelledError,
    CTFdClient,
    CTFdError,
    LockedChallengeError,
    filename_from_file_url,
    normalize_base_url,
    redact_secret,
)
from .markdown_gen import render_challenge_readme, render_root_readme
from .models import (
    ArchivedChallenge,
    ChallengeRecord,
    CrawlConfig,
    CrawlSummary,
    SavedAttachment,
    SyncMode,
)
from .output_plan import validate_output_root as _validate_output_root
from .transliteration import (
    safe_category_dir_name,
    safe_challenge_dir_name,
)


def _sync_challenge_attachments(
    client: CTFdClient,
    record: ChallengeRecord,
    challenge_dir: Path,
    sanitized_challenge_name: str,
    sync_mode: SyncMode,
    cancel_event: threading.Event,
) -> list[SavedAttachment]:
    """Download and archive native CTFd attachments for one challenge."""
    if not record.file_urls:
        return []

    challenge_dir.mkdir(parents=True, exist_ok=True)
    used_names: set[str] = set()
    saved_attachments: list[SavedAttachment] = []

    if sync_mode == SyncMode.OVERWRITE:
        # Remove previous attachment/archive files in the challenge dir (keep README until replaced).
        for existing in list(challenge_dir.iterdir()):
            if existing.name == "README.md":
                continue
            ensure_not_symlink(existing)
            if existing.is_file():
                existing.unlink()

    # Pre-check incremental skip candidates by URL filename.
    url_hints: list[tuple[str, str]] = [(url, filename_from_file_url(url)) for url in record.file_urls]

    pending_compressed_urls: list[tuple[str, str]] = []
    pending_uncompressed_urls: list[tuple[str, str]] = []

    if sync_mode == SyncMode.INCREMENTAL:
        # Step 1: check already-compressed attachments on disk (by extension or existing magic bytes).
        for url, url_name in url_hints:
            expected_name = disambiguate_filename(url_name, used_names, preserve_extension=True)
            target = challenge_dir / expected_name
            already_on_disk_compressed = (
                target.is_file()
                and not target.is_symlink()
                and target.stat().st_size > 0
                and (has_compressed_extension(url_name) or has_compressed_magic(target))
            )
            if already_on_disk_compressed:
                saved_attachments.append(
                    SavedAttachment(
                        original_name=url_name,
                        saved_name=expected_name,
                        storage_mode="as_is",
                        size_bytes=target.stat().st_size,
                        sha256=sha256_file(target),
                        skipped_existing=True,
                    )
                )
            else:
                used_names.discard(expected_name.casefold())
                if has_compressed_extension(url_name):
                    pending_compressed_urls.append((url, url_name))
                else:
                    pending_uncompressed_urls.append((url, url_name))

        # Step 2: if all non-compressed-extension files are already bundled inside existing tar.gz, skip!
        if pending_uncompressed_urls:
            expected_bundle = choose_bundle_filename(sanitized_challenge_name, set(used_names))
            bundle_path = challenge_dir / expected_bundle
            expected_members = [name for _, name in pending_uncompressed_urls]
            if tar_gz_contains_members(bundle_path, expected_members):
                used_names.add(expected_bundle.casefold())
                bundle_sha = sha256_file(bundle_path)
                bundle_size = bundle_path.stat().st_size
                for _, member_name in pending_uncompressed_urls:
                    saved_attachments.append(
                        SavedAttachment(
                            original_name=member_name,
                            saved_name=expected_bundle,
                            storage_mode="tar_gz",
                            size_bytes=bundle_size,
                            sha256=bundle_sha,
                            skipped_existing=True,
                        )
                    )
                pending_uncompressed_urls = []
        urls_to_download = [u for u, _ in (*pending_compressed_urls, *pending_uncompressed_urls)]
    else:
        urls_to_download = list(record.file_urls)

    if not urls_to_download:
        return saved_attachments

    with tempfile.TemporaryDirectory(prefix=".stage-", dir=challenge_dir) as stage_str:
        stage_dir = Path(stage_str)
        downloaded_compressed: list[tuple[Path, str, str, int]] = []
        downloaded_uncompressed: list[tuple[Path, str]] = []

        for file_url in urls_to_download:
            if cancel_event.is_set():
                raise CrawlCancelledError("Crawl cancelled by user.")
            temp_path, orig_name, digest, size_bytes = client.download_file(file_url, stage_dir)
            if is_already_compressed(temp_path, orig_name):
                downloaded_compressed.append((temp_path, orig_name, digest, size_bytes))
            else:
                downloaded_uncompressed.append((temp_path, orig_name))

        # Place already-compressed files verbatim with cross-platform safe naming.
        for temp_path, orig_name, digest, size_bytes in downloaded_compressed:
            safe_name = disambiguate_filename(orig_name, used_names, preserve_extension=True)
            dest = challenge_dir / safe_name
            ensure_not_symlink(dest)
            os.replace(temp_path, dest)
            saved_attachments.append(
                SavedAttachment(
                    original_name=orig_name,
                    saved_name=safe_name,
                    storage_mode="as_is",
                    size_bytes=size_bytes,
                    sha256=digest,
                    skipped_existing=False,
                )
            )

        # Bundle all uncompressed attachments into <Sanitized_Challenge_Name>.tar.gz (or collision fallback).
        if downloaded_uncompressed:
            bundle_name = choose_bundle_filename(sanitized_challenge_name, used_names)
            bundle_path = challenge_dir / bundle_name
            tar_entries = [(orig_name, temp_path) for temp_path, orig_name in downloaded_uncompressed]
            bundle_sha, bundle_size = create_deterministic_tar_gz(bundle_path, tar_entries)
            for _, orig_name in downloaded_uncompressed:
                saved_attachments.append(
                    SavedAttachment(
                        original_name=orig_name,
                        saved_name=bundle_name,
                        storage_mode="tar_gz",
                        size_bytes=bundle_size,
                        sha256=bundle_sha,
                        skipped_existing=False,
                    )
                )

    return saved_attachments


def crawl_ctfd(
    config: CrawlConfig,
    *,
    client: CTFdClient | None = None,
    cancel_event: threading.Event | None = None,
    on_progress: Callable[[int, int, str], None] | None = None,
    on_challenge: Callable[[str, str, str, int], None] | None = None,
    on_log: Callable[[str], None] | None = None,
) -> CrawlSummary:
    """Run a complete CTFd competition crawl and write the output directory tree."""
    stop_event = cancel_event or threading.Event()
    normalized_url = normalize_base_url(config.base_url)
    output_root, _ = _validate_output_root(config.stored_path, config.folder_name)

    def export(root: Path) -> CrawlSummary:
        return _write_export(
            config, normalized_url, root, stop_event, client, on_progress, on_challenge, on_log
        )

    if config.sync_mode != SyncMode.OVERWRITE:
        return export(output_root)

    if output_root == output_root.parent or output_root == Path.home().resolve():
        raise ValueError(f"Refusing to overwrite protected path: {output_root}")

    # A clean export must not remove the previous directory on a failed
    # list request, cancellation or a failed rename. Stage on the same volume.
    previous = output_root.stat() if output_root.exists() else None
    stage = Path(tempfile.mkdtemp(dir=output_root.parent, prefix=".scrawl-"))
    old = stage / "previous"
    fresh = stage / "new"
    try:
        summary = export(fresh)
        summary.output_root = output_root
        if summary.cancelled or stop_event.is_set():
            summary.cancelled = True
            summary.archived_challenges.clear()
            summary.challenges_archived = summary.categories_count = 0
            return summary
        ensure_not_symlink(output_root)
        current = output_root.stat() if output_root.exists() else None
        if current != previous:
            raise OSError("The destination changed during export. Review the folder and retry.")
        if previous is not None:
            if not summary.archived_challenges and any(output_root.iterdir()):
                raise CTFdError("Empty export. The existing folder was not replaced.")
            output_root.rename(old)
        try:
            fresh.rename(output_root)
        except OSError:
            if old.exists():
                old.rename(output_root)
            raise
        if old.exists():
            shutil.rmtree(old)
        return summary
    finally:
        # Keep a recoverable backup if even the restore operation failed.
        if not old.exists():
            shutil.rmtree(stage)


def _write_export(
    config: CrawlConfig,
    normalized_url: str,
    output_root: Path,
    stop_event: threading.Event,
    client: CTFdClient | None,
    on_progress: Callable[[int, int, str], None] | None,
    on_challenge: Callable[[str, str, str, int], None] | None,
    on_log: Callable[[str], None] | None,
) -> CrawlSummary:
    def emit_log(msg: str) -> None:
        if on_log is not None:
            on_log(redact_secret(msg, config.credential))

    def emit_progress(done: int, total: int, status: str) -> None:
        if on_progress is not None:
            on_progress(done, total, redact_secret(status, config.credential))

    def emit_challenge(category: str, challenge: str, state: str, file_count: int) -> None:
        if on_challenge is not None:
            on_challenge(category, challenge, state, file_count)

    if stop_event.is_set():
        raise CrawlCancelledError("Crawl cancelled by user.")
    output_root.mkdir(parents=True, exist_ok=True)
    crawled_utc = dt.datetime.now(dt.UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")

    owns_client = client is None
    active_client = client or CTFdClient(
        normalized_url,
        config.credential,
        cancel_event=stop_event,
        on_log=emit_log,
    )

    archived: list[ArchivedChallenge] = []
    warnings: list[str] = []
    skipped = 0
    cancelled = False
    allocated_dirs: set[tuple[str, str]] = set()

    try:
        emit_progress(0, 0, "Fetching challenge list from CTFd API...")
        challenge_rows = active_client.list_challenges()
        total = len(challenge_rows)
        emit_log(f"Discovered {total} challenge(s) from {normalized_url}/api/v1/challenges.")
        emit_progress(0, total, f"Found {total} challenge(s).")

        for idx, row in enumerate(challenge_rows, start=1):
            if stop_event.is_set():
                cancelled = True
                emit_log("Crawl cancelled by user.")
                break

            cid = int(row["id"])
            row_name = str(row.get("name") or f"challenge-{cid}")
            row_cat = str(row.get("category") or "uncategorized")
            emit_progress(idx - 1, total, f"Crawling [{row_cat}] {row_name}...")

            try:
                record = active_client.get_challenge(cid, summary_row=row)
            except CrawlCancelledError:
                cancelled = True
                emit_log("Crawl cancelled by user.")
                break
            except LockedChallengeError as exc:
                skipped += 1
                msg = redact_secret(f"Skipped locked challenge #{cid} ({row_name}): {exc}", config.credential)
                warnings.append(msg)
                emit_log(msg)
                emit_challenge(row_cat, row_name, "Locked", 0)
                emit_progress(idx, total, f"Skipped locked: {row_name}")
                continue
            except CTFdError as exc:
                skipped += 1
                msg = redact_secret(f"Warning on challenge #{cid} ({row_name}): {exc}", config.credential)
                warnings.append(msg)
                emit_log(msg)
                emit_challenge(row_cat, row_name, "Error", 0)
                if config.sync_mode == SyncMode.OVERWRITE:
                    raise CTFdError("A challenge could not be read. Clean overwrite cancelled.") from exc
                emit_progress(idx, total, f"Error on: {row_name}")
                continue

            cat_comp = safe_category_dir_name(record.category)
            chal_comp = safe_challenge_dir_name(record.name)
            chal_dir_name = chal_comp.name

            # Prevent case-insensitive NTFS directory collisions inside the same category.
            alloc_key = (cat_comp.name.casefold(), chal_dir_name.casefold())
            if alloc_key in allocated_dirs:
                chal_dir_name = f"{chal_dir_name}_{record.challenge_id}"
                alloc_key = (cat_comp.name.casefold(), chal_dir_name.casefold())
            allocated_dirs.add(alloc_key)

            cat_path = output_root / cat_comp.name
            ensure_not_symlink(cat_path)
            cat_path.mkdir(parents=True, exist_ok=True)
            chal_path = cat_path / chal_dir_name
            ensure_not_symlink(chal_path)
            chal_path.mkdir(parents=True, exist_ok=True)

            try:
                saved_atts = _sync_challenge_attachments(
                    active_client,
                    record,
                    chal_path,
                    chal_dir_name,
                    config.sync_mode,
                    stop_event,
                )
            except CrawlCancelledError:
                cancelled = True
                emit_log("Crawl cancelled while downloading attachments.")
                break
            except (CTFdError, OSError) as exc:
                skipped += 1
                msg = redact_secret(
                    f"Attachment error on challenge #{cid} ({record.name}): {exc}", config.credential
                )
                warnings.append(msg)
                emit_log(msg)
                emit_challenge(record.category, record.name, "Partial", 0)
                if config.sync_mode == SyncMode.OVERWRITE:
                    raise CTFdError("An attachment could not be saved. Clean overwrite cancelled.") from exc
                saved_atts = []

            external_links = extract_external_links(
                record.description, record.connection_info, normalized_url
            )
            readme_md = render_challenge_readme(
                record,
                saved_atts,
                external_links,
                folder_truncated=chal_comp.truncated,
            )
            atomic_write_text(chal_path / "README.md", readme_md)

            relative_dir = f"{cat_comp.name}/{chal_dir_name}"
            status_label = (
                "Skipped (Synced)"
                if saved_atts and all(att.skipped_existing for att in saved_atts)
                else "Archived"
            )
            archived.append(
                ArchivedChallenge(
                    record=record,
                    category_dir=cat_comp.name,
                    challenge_dir=chal_dir_name,
                    relative_dir=relative_dir,
                    attachments=tuple(saved_atts),
                    external_links=tuple(external_links),
                    folder_truncated=chal_comp.truncated,
                    status=status_label,
                )
            )
            emit_challenge(record.category, record.name, status_label, len(saved_atts))
            emit_progress(idx, total, f"Archived [{record.category}] {record.name}")

        cancelled = cancelled or stop_event.is_set()
        if not cancelled:
            root_readme = render_root_readme(
                config.folder_name.strip(),
                normalized_url,
                crawled_utc,
                archived,
            )
            atomic_write_text(output_root / "README.md", root_readme)

        summary = CrawlSummary(
            base_url=normalized_url,
            output_root=output_root,
            crawled_utc=crawled_utc,
            categories_count=len({a.category_dir for a in archived}),
            challenges_archived=len(archived),
            challenges_skipped=skipped,
            archived_challenges=archived,
            warnings=warnings,
            cancelled=cancelled,
        )
        final_msg = (
            f"Cancelled after archiving {len(archived)} challenge(s)."
            if cancelled
            else f"Completed: {len(archived)} challenge(s) across {summary.categories_count} categories."
        )
        emit_progress(len(archived) + skipped, max(len(challenge_rows), 1), final_msg)
        return summary
    finally:
        if owns_client:
            active_client.close()
