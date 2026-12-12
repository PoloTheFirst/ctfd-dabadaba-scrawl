"""Discord compatibility helpers for attachment uploads, channel/thread names, and Markdown."""

from __future__ import annotations

import hashlib
import re

from .transliteration import extract_safe_extension

DISCORD_MAX_NAME_LEN = 100
_DISCORD_ATTACHMENT_ALLOWED_RE = re.compile(r"^[A-Za-z0-9._-]+$")
_DISCORD_CHANNEL_UNSAFE_RE = re.compile(r"[^a-z0-9_-]+")
_DISCORD_THREAD_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]+")
_MARKDOWN_SPECIALS: tuple[str, ...] = ("\\", "*", "_", "~", "`", "|", ">")


def discord_attachment_filename(name: str, *, max_len: int = DISCORD_MAX_NAME_LEN) -> str:
    """Return a Discord-upload-safe ASCII filename with deterministic collision disambiguation.

    Discord strips or alters spaces, control bytes, and non-ASCII characters during
    upload. Whenever normalization alters ``name``, a deterministic 8-hex SHA-256 tag
    derived from the original filename is appended before the extension so distinct
    filenames never collide.
    """
    if max_len < 24:
        raise ValueError("max_len must be at least 24")

    ext = extract_safe_extension(name)
    stem = name[: len(name) - len(ext)] if ext else name

    # Check if already strictly clean for Discord without modification.
    if (
        name
        and len(name) <= max_len
        and not name.startswith(".")
        and ".." not in name
        and _DISCORD_ATTACHMENT_ALLOWED_RE.fullmatch(name)
    ):
        return name

    digest = hashlib.sha256(name.encode("utf-8")).hexdigest()[:8]
    ascii_stem = re.sub(r"[^A-Za-z0-9_-]+", "_", stem).strip("._-")
    if not ascii_stem:
        ascii_stem = "file"

    suffix = f"_{digest}{ext}"
    if len(suffix) >= max_len:
        suffix = f"_{digest}"

    budget = max_len - len(suffix)
    truncated_stem = ascii_stem[:budget].rstrip("._-")
    if not truncated_stem:
        truncated_stem = "f"
    return f"{truncated_stem}{suffix}"


def format_discord_thread_name(
    category: str,
    challenge_name: str,
    *,
    max_len: int = DISCORD_MAX_NAME_LEN,
) -> str:
    """Format a lowercase Discord thread name: ``category - challenge_name`` (<= 100 chars)."""
    if max_len < 16:
        raise ValueError("max_len must be at least 16")

    clean_cat = _DISCORD_THREAD_CONTROL_RE.sub(" ", category.strip().lower())
    clean_cat = re.sub(r"\s+", " ", clean_cat).strip() or "uncategorized"

    clean_chal = _DISCORD_THREAD_CONTROL_RE.sub(" ", challenge_name.strip().lower())
    clean_chal = re.sub(r"\s+", " ", clean_chal).strip() or "challenge"

    combined = f"{clean_cat} - {clean_chal}"
    if len(combined) <= max_len:
        return combined

    digest = hashlib.sha256(f"{category}\0{challenge_name}".encode()).hexdigest()[:6]
    suffix = f"~{digest}"
    budget = max_len - len(suffix)
    return combined[:budget].rstrip(" -") + suffix


def format_discord_channel_name(
    category: str,
    challenge_name: str,
    *,
    max_len: int = DISCORD_MAX_NAME_LEN,
) -> str:
    """Format a strict Discord text-channel slug (lowercase ``[a-z0-9-_]``, <= 100 chars)."""
    if max_len < 16:
        raise ValueError("max_len must be at least 16")

    cat_slug = _DISCORD_CHANNEL_UNSAFE_RE.sub("-", category.strip().lower()).strip("-_")
    cat_slug = re.sub(r"-{2,}", "-", cat_slug) or "uncategorized"

    chal_slug = _DISCORD_CHANNEL_UNSAFE_RE.sub("-", challenge_name.strip().lower()).strip("-_")
    chal_slug = re.sub(r"-{2,}", "-", chal_slug) or "challenge"

    combined = f"{cat_slug}-{chal_slug}"
    if len(combined) <= max_len:
        return combined

    digest = hashlib.sha256(f"{category}\0{challenge_name}".encode()).hexdigest()[:6]
    suffix = f"-{digest}"
    budget = max_len - len(suffix)
    return combined[:budget].rstrip("-_") + suffix


def escape_discord_markdown(text: str) -> str:
    """Escape Discord Markdown control characters (\\, *, _, ~, `, |, >)."""
    escaped = text
    for char in _MARKDOWN_SPECIALS:
        escaped = escaped.replace(char, f"\\{char}")
    return escaped
