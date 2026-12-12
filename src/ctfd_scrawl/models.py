"""Typed domain models for CTFd Dabadaba Scrawl.

By design, ``ChallengeRecord`` excludes social/scoring counters such as likes,
upvotes/downvotes, ratings, and solve counts.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Literal


class SyncMode(StrEnum):
    """Output synchronization mode."""

    INCREMENTAL = "incremental"
    OVERWRITE = "overwrite"


@dataclass(frozen=True, slots=True)
class CrawlConfig:
    """User-provided crawl session configuration."""

    base_url: str
    folder_name: str
    stored_path: Path
    credential: str
    sync_mode: SyncMode = SyncMode.INCREMENTAL


@dataclass(frozen=True, slots=True)
class HintRecord:
    """A CTFd challenge hint (locked or unlocked)."""

    hint_id: int
    cost: int
    content: str | None
    title: str | None = None


@dataclass(frozen=True, slots=True)
class SavedAttachment:
    """Metadata for a single downloaded native attachment on disk."""

    original_name: str
    saved_name: str
    storage_mode: Literal["as_is", "tar_gz"]
    size_bytes: int
    sha256: str
    skipped_existing: bool = False


@dataclass(frozen=True, slots=True)
class ChallengeRecord:
    """Sanitized CTFd challenge metadata (strictly omitting likes/ratings/solves)."""

    challenge_id: int
    name: str
    category: str
    value: int | str
    challenge_type: str
    author: str | None
    solved_by_me: bool
    description: str
    connection_info: str | None
    tags: tuple[str, ...] = ()
    hints: tuple[HintRecord, ...] = ()
    file_urls: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class ArchivedChallenge:
    """Outcome for one archived challenge directory."""

    record: ChallengeRecord
    category_dir: str
    challenge_dir: str
    relative_dir: str
    attachments: tuple[SavedAttachment, ...] = ()
    external_links: tuple[str, ...] = ()
    folder_truncated: bool = False
    status: str = "archived"


@dataclass(slots=True)
class CrawlSummary:
    """Aggregate summary returned at the end of a crawl run."""

    base_url: str
    output_root: Path
    crawled_utc: str
    categories_count: int
    challenges_archived: int
    challenges_skipped: int
    archived_challenges: list[ArchivedChallenge] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    cancelled: bool = False
