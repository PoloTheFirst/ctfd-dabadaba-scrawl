"""Attachment compression detection, deterministic .tar.gz bundling, and external URL extraction."""
from __future__ import annotations

import gzip
import hashlib
import os
import re
import tarfile
import tempfile
from collections.abc import Sequence
from pathlib import Path
from urllib.parse import urlsplit

from .transliteration import safe_path_component

COMPRESSED_EXTENSIONS: tuple[str, ...] = (
    ".tar.gz",
    ".tar.bz2",
    ".tar.xz",
    ".tar.zst",
    ".tgz",
    ".zip",
    ".7z",
    ".rar",
    ".xz",
    ".bz2",
    ".zst",
    ".gz",
    ".tar",
)

_MAGIC_PREFIXES: tuple[bytes, ...] = (
    b"PK\x03\x04",          # ZIP
    b"PK\x05\x06",          # ZIP (empty)
    b"PK\x07\x08",          # ZIP (spanned)
    b"\x1f\x8b",            # GZIP (.gz / .tar.gz / .tgz)
    b"\x37\x7a\xbc\xaf\x27\x1c",  # 7-Zip
    b"Rar!\x1a\x07\x00",    # RAR4
    b"Rar!\x1a\x07\x01\x00",  # RAR5
    b"\xfd7zXZ\x00",        # XZ
    b"BZh",                 # BZIP2
    b"\x28\xb5\x2f\xfd",    # Zstandard
)

_MD_LINK_RE = re.compile(r"\[[^\]]*\]\((https?://[^)\s]+)\)", re.IGNORECASE)
_HTML_HREF_RE = re.compile(r'href\s*=\s*["\'](https?://[^"\']+)["\']', re.IGNORECASE)
_BARE_URL_RE = re.compile(r"https?://[^\s<>()\"'`]+", re.IGNORECASE)


def has_compressed_extension(filename: str) -> bool:
    """Return True if ``filename`` ends with a known compressed or archive extension."""
    lower = filename.strip().lower()
    return any(lower.endswith(ext) for ext in COMPRESSED_EXTENSIONS)


def has_compressed_magic(path: Path) -> bool:
    """Return True if ``path`` starts with known archive/compression magic bytes."""
    with path.open("rb") as handle:
        header = handle.read(512)
    if any(header.startswith(sig) for sig in _MAGIC_PREFIXES):
        return True
    # POSIX ustar tar signature sits at offset 257..263.
    return len(header) >= 263 and header[257:263] in (b"ustar\x00", b"ustar ")


def is_already_compressed(path: Path, original_filename: str) -> bool:
    """Detect already-compressed/archived files via BOTH magic bytes and file extensions."""
    return has_compressed_extension(original_filename) or has_compressed_magic(path)


def sha256_file(path: Path) -> str:
    """Compute hex SHA-256 of a regular file."""
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def ensure_not_symlink(path: Path) -> None:
    """Guard against writing through symlinks inside output directories."""
    if path.is_symlink():
        raise OSError(f"Refusing to write through symlink: {path}")


def atomic_write_text(path: Path, content: str) -> None:
    """Atomically write UTF-8 text to ``path`` without following symlinks."""
    ensure_not_symlink(path.parent)
    ensure_not_symlink(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_fd, tmp_name = tempfile.mkstemp(prefix=".write-", dir=path.parent)
    staging = Path(tmp_name)
    try:
        with os.fdopen(tmp_fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
        os.replace(staging, path)
    except BaseException:
        staging.unlink(missing_ok=True)
        raise


def clean_archive_member_name(original_name: str) -> str:
    """Return a clean, non-traversing relative filename for storage inside a .tar.gz."""
    normalized = original_name.replace("\\", "/")
    parts = [part for part in normalized.split("/") if part not in ("", ".", "..")]
    if not parts:
        return "attachment.bin"
    return parts[-1]


def disambiguate_filename(
    desired_name: str,
    used_casefolded: set[str],
    *,
    preserve_extension: bool = True,
) -> str:
    """Disambiguate a filename deterministically against ``used_casefolded``."""
    safe = safe_path_component(desired_name, preserve_extension=preserve_extension).name
    if safe.casefold() not in used_casefolded:
        used_casefolded.add(safe.casefold())
        return safe

    lower = safe.lower()
    ext = ""
    for compound in (".tar.gz", ".tar.bz2", ".tar.xz", ".tar.zst"):
        if lower.endswith(compound) and len(safe) > len(compound):
            ext = safe[-len(compound) :]
            break
    if not ext and "." in safe and not safe.startswith("."):
        idx = safe.rfind(".")
        ext = safe[idx:]
    stem = safe[: len(safe) - len(ext)] if ext else safe

    counter = 2
    while True:
        candidate = f"{stem}_{counter}{ext}"
        if candidate.casefold() not in used_casefolded:
            used_casefolded.add(candidate.casefold())
            return candidate
        counter += 1


def choose_bundle_filename(
    sanitized_challenge_name: str,
    used_casefolded: set[str],
) -> str:
    """Pick ``<Sanitized_Challenge_Name>.tar.gz`` or deterministic collision fallback."""
    candidates = [
        f"{sanitized_challenge_name}.tar.gz",
        f"{sanitized_challenge_name}_files.tar.gz",
    ]
    for candidate in candidates:
        if candidate.casefold() not in used_casefolded:
            used_casefolded.add(candidate.casefold())
            return candidate

    counter = 2
    while True:
        candidate = f"{sanitized_challenge_name}_files_{counter}.tar.gz"
        if candidate.casefold() not in used_casefolded:
            used_casefolded.add(candidate.casefold())
            return candidate
        counter += 1


def create_deterministic_tar_gz(
    dest_path: Path,
    entries: Sequence[tuple[str, Path]],
) -> tuple[str, int]:
    """Bundle uncompressed files into a deterministic, reproducible ``.tar.gz`` archive."""
    ensure_not_symlink(dest_path.parent)
    ensure_not_symlink(dest_path)
    dest_path.parent.mkdir(parents=True, exist_ok=True)

    tmp_fd, tmp_name = tempfile.mkstemp(prefix=".tar-", dir=dest_path.parent)
    staging = Path(tmp_name)
    used_members: set[str] = set()
    try:
        with (
            os.fdopen(tmp_fd, "wb") as raw_handle,
            gzip.GzipFile(
                filename="", mode="wb", mtime=0, compresslevel=6, fileobj=raw_handle
            ) as gz_handle,
            tarfile.open(fileobj=gz_handle, mode="w|") as tar,
        ):
            for original_name, src_path in entries:
                member_base = clean_archive_member_name(original_name)
                member_name = member_base
                if member_name.casefold() in used_members:
                    stem, dot, ext = member_base.rpartition(".")
                    if not dot or not stem:
                        stem, ext = member_base, ""
                    else:
                        ext = "." + ext
                    n = 2
                    while f"{stem}_{n}{ext}".casefold() in used_members:
                        n += 1
                    member_name = f"{stem}_{n}{ext}"
                used_members.add(member_name.casefold())

                size = src_path.stat().st_size
                info = tarfile.TarInfo(name=member_name)
                info.size = size
                info.mtime = 0
                info.mode = 0o644
                info.uid = 0
                info.gid = 0
                info.uname = ""
                info.gname = ""
                with src_path.open("rb") as src_stream:
                    tar.addfile(info, src_stream)

        digest = sha256_file(staging)
        archive_size = staging.stat().st_size
        os.replace(staging, dest_path)
        return digest, archive_size
    except BaseException:
        staging.unlink(missing_ok=True)
        raise


def tar_gz_contains_members(archive_path: Path, expected_names: Sequence[str]) -> bool:
    """Return True if ``archive_path`` is a valid .tar.gz containing all expected member names."""
    if not archive_path.is_file() or archive_path.is_symlink():
        return False
    try:
        with tarfile.open(archive_path, "r:gz") as tar:
            present = {Path(member.name).name for member in tar.getmembers() if member.isfile()}
    except (OSError, tarfile.TarError):
        return False
    expected = {clean_archive_member_name(name) for name in expected_names}
    return expected.issubset(present)


def extract_external_links(
    description: str,
    connection_info: str | None = None,
    base_url: str = "",
) -> list[str]:
    """Extract deduplicated external HTTP(S) URLs from challenge text.

    Native CTFd attachment links on ``base_url`` (under ``/files/``) are excluded.
    """
    combined = description or ""
    if connection_info:
        combined = f"{combined}\n{connection_info}"

    base_host = (urlsplit(base_url).hostname or "").lower() if base_url else ""
    found: list[str] = []
    seen: set[str] = set()

    positioned: list[tuple[int, str]] = []
    for regex in (_MD_LINK_RE, _HTML_HREF_RE):
        for match in regex.finditer(combined):
            positioned.append((match.start(1), match.group(1)))
    for match in _BARE_URL_RE.finditer(combined):
        positioned.append((match.start(0), match.group(0)))
    positioned.sort(key=lambda item: item[0])

    for _, raw_url in positioned:
        cleaned = raw_url.rstrip(".,;!?])}>'\"")
        parsed = urlsplit(cleaned)
        if parsed.scheme.lower() not in ("http", "https") or not parsed.hostname:
            continue
        if base_host and parsed.hostname.lower() == base_host and "/files/" in parsed.path:
            continue
        if cleaned not in seen:
            seen.add(cleaned)
            found.append(cleaned)

    return found
