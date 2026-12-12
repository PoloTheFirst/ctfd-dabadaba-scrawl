"""Markdown generator for root competition README.md and per-challenge README.md.

Strict negative constraint: NEVER render likes, upvotes/downvotes, ratings, or
solve counts anywhere in generated README files.
"""

from __future__ import annotations

from collections.abc import Sequence
from urllib.parse import quote

from .models import ArchivedChallenge, ChallengeRecord, SavedAttachment


def _md_escape_cell(value: str) -> str:
    return value.replace("|", "\\|").replace("\r\n", " ").replace("\n", " ").strip()


def _md_link_path(relative_path: str) -> str:
    return "/".join(quote(part, safe="") for part in relative_path.split("/"))


def render_challenge_readme(
    record: ChallengeRecord,
    attachments: Sequence[SavedAttachment],
    external_links: Sequence[str],
    *,
    folder_truncated: bool = False,
) -> str:
    """Render a per-challenge ``README.md`` with full allowed metadata."""
    solved_label = "Solved" if record.solved_by_me else "Unsolved"
    lines: list[str] = [
        f"# {record.name}",
        "",
        "| Field | Value |",
        "| :--- | :--- |",
        f"| **Challenge Name** | {_md_escape_cell(record.name)} |",
        f"| **Category** | {_md_escape_cell(record.category)} |",
        f"| **Point Value** | {record.value} |",
        f"| **Challenge Type** | {_md_escape_cell(record.challenge_type)} |",
    ]
    if record.author:
        lines.append(f"| **Author** | {_md_escape_cell(record.author)} |")
    lines.append(f"| **Solved Status** | {solved_label} |")
    if folder_truncated:
        lines.append(
            "| **Directory Note** | Directory name was hash-truncated to stay within 240 UTF-8 bytes; full original name is preserved above. |"
        )

    lines.extend(["", "## Description", ""])
    desc = record.description.strip()
    lines.append(desc if desc else "_No description provided._")

    if record.connection_info:
        lines.extend(
            [
                "",
                "## Connection Info",
                "",
                "```text",
                record.connection_info,
                "```",
            ]
        )

    if record.tags:
        lines.extend(["", "## Tags", ""])
        lines.append(", ".join(f"`{tag}`" for tag in record.tags))

    if record.hints:
        lines.extend(["", "## Hints", ""])
        for idx, hint in enumerate(record.hints, start=1):
            heading = f"{idx}. **Cost: {hint.cost} pts**"
            if hint.title:
                heading += f" — {hint.title}"
            if hint.content is not None and hint.content.strip():
                lines.append(f"{heading}: {hint.content.strip()}")
            else:
                lines.append(f"{heading}: _(Locked)_")

    if attachments:
        lines.extend(
            [
                "",
                "## Attachments",
                "",
                "| Original Filename | Saved File | Storage | Bytes | SHA-256 |",
                "| :--- | :--- | :--- | ---: | :--- |",
            ]
        )
        for att in attachments:
            mode_label = "Kept as-is" if att.storage_mode == "as_is" else "Bundled (.tar.gz)"
            link = f"[`{att.saved_name}`]({_md_link_path(att.saved_name)})"
            lines.append(
                f"| `{_md_escape_cell(att.original_name)}` | {link} | {mode_label} | {att.size_bytes} | `{att.sha256}` |"
            )

    if external_links:
        lines.extend(["", "## External Links", ""])
        for url in external_links:
            lines.append(f"- <{url}>")

    return "\n".join(lines).rstrip() + "\n"


def render_root_readme(
    folder_name: str,
    base_url: str,
    crawled_utc: str,
    archived: Sequence[ArchivedChallenge],
) -> str:
    """Render the competition root ``README.md`` summary index."""
    categories = sorted({item.category_dir for item in archived})
    lines: list[str] = [
        f"# {folder_name}",
        "",
        f"- **Competition Base URL:** {base_url}",
        f"- **Crawl Timestamp (UTC):** `{crawled_utc}`",
        f"- **Total Categories:** {len(categories)}",
        f"- **Total Challenges:** {len(archived)}",
        "",
        "## Challenge Index",
        "",
        "| Category | Challenge | Points | Type | Solved | Directory |",
        "| :--- | :--- | ---: | :--- | :--- | :--- |",
    ]

    ordered = sorted(
        archived,
        key=lambda item: (
            item.category_dir.casefold(),
            item.record.name.casefold(),
            item.record.challenge_id,
        ),
    )
    for item in ordered:
        solved_label = "Solved" if item.record.solved_by_me else "Unsolved"
        dir_link = f"[{item.relative_dir}]({_md_link_path(item.relative_dir)}/README.md)"
        lines.append(
            f"| {_md_escape_cell(item.record.category)} "
            f"| {_md_escape_cell(item.record.name)} "
            f"| {item.record.value} "
            f"| {_md_escape_cell(item.record.challenge_type)} "
            f"| {solved_label} "
            f"| {dir_link} |"
        )

    return "\n".join(lines).rstrip() + "\n"
