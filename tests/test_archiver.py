"""Unit tests for magic-byte/extension compression detection, .tar.gz bundling, and links."""

from __future__ import annotations

import gzip
import tarfile
import zipfile
from pathlib import Path

import pytest

from ctfd_scrawl.archiver import (
    choose_bundle_filename,
    create_deterministic_tar_gz,
    extract_external_links,
    has_compressed_extension,
    has_compressed_magic,
    is_already_compressed,
    tar_gz_contains_members,
)


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("bundle.zip", True),
        ("archive.TAR.GZ", True),
        ("archive.tgz", True),
        ("dump.7z", True),
        ("data.rar", True),
        ("blob.xz", True),
        ("blob.bz2", True),
        ("blob.zst", True),
        ("blob.gz", True),
        ("files.tar", True),
        ("chall.py", False),
        ("binary.elf", False),
        ("notes.txt", False),
    ],
)
def test_extension_compression_detection(name: str, expected: bool) -> None:
    assert has_compressed_extension(name) is expected


def test_magic_byte_compression_detection_on_extensionless_files(tmp_path: Path) -> None:
    # Real ZIP without extension
    zip_blob = tmp_path / "mystery_zip"
    with zipfile.ZipFile(zip_blob, "w") as zf:
        zf.writestr("flag.txt", "demo")
    assert has_compressed_magic(zip_blob) is True
    assert is_already_compressed(zip_blob, "mystery_zip") is True

    # Real GZIP without extension
    gz_blob = tmp_path / "mystery_gz"
    with gzip.open(gz_blob, "wb") as gf:
        gf.write(b"hello gzip")
    assert has_compressed_magic(gz_blob) is True
    assert is_already_compressed(gz_blob, "mystery_gz") is True

    # Real POSIX ustar TAR without extension
    tar_blob = tmp_path / "mystery_tar"
    src = tmp_path / "inner.txt"
    src.write_text("inner", encoding="utf-8")
    with tarfile.open(tar_blob, "w", format=tarfile.USTAR_FORMAT) as tf:
        tf.add(src, arcname="inner.txt")
    assert has_compressed_magic(tar_blob) is True

    # Synthetic headers for 7z, RAR5, XZ, BZ2, ZSTD
    for label, magic in (
        ("sevenz", b"\x37\x7a\xbc\xaf\x27\x1c" + b"\x00" * 16),
        ("rar5", b"Rar!\x1a\x07\x01\x00" + b"\x00" * 16),
        ("xz", b"\xfd7zXZ\x00" + b"\x00" * 16),
        ("bz2", b"BZh91AY&SY"),
        ("zstd", b"\x28\xb5\x2f\xfd" + b"\x00" * 16),
    ):
        blob = tmp_path / f"noext_{label}"
        blob.write_bytes(magic)
        assert has_compressed_magic(blob) is True

    # Uncompressed plain text & ELF header
    plain = tmp_path / "chall.py"
    plain.write_text("print('hi')\n", encoding="utf-8")
    assert is_already_compressed(plain, "chall.py") is False

    elf = tmp_path / "pwn_bin"
    elf.write_bytes(b"\x7fELF" + b"\x00" * 64)
    assert is_already_compressed(elf, "pwn_bin") is False


def test_deterministic_tar_gz_and_collision_disambiguation(tmp_path: Path) -> None:
    f1 = tmp_path / "chal.py"
    f2 = tmp_path / "Dockerfile"
    f1.write_text("x = 1\n", encoding="utf-8")
    f2.write_text("FROM alpine\n", encoding="utf-8")

    out1 = tmp_path / "Alpha.tar.gz"
    out2 = tmp_path / "Alpha_copy.tar.gz"
    sha1, size1 = create_deterministic_tar_gz(out1, [("chal.py", f1), ("Dockerfile", f2)])
    sha2, size2 = create_deterministic_tar_gz(out2, [("chal.py", f1), ("Dockerfile", f2)])
    assert sha1 == sha2
    assert size1 == size2
    assert tar_gz_contains_members(out1, ["chal.py", "Dockerfile"]) is True
    assert tar_gz_contains_members(out1, ["missing.txt"]) is False

    # Collision disambiguation (case-insensitive for NTFS safety)
    used = {"alpha.tar.gz"}
    first_fallback = choose_bundle_filename("Alpha", used)
    assert first_fallback == "Alpha_files.tar.gz"
    second_fallback = choose_bundle_filename("Alpha", used)
    assert second_fallback == "Alpha_files_2.tar.gz"


def test_extract_external_links_deduplicates_and_excludes_native_ctfd_files() -> None:
    desc = (
        "Download the handout from [Google Drive](https://drive.google.com/file/d/demo123/view) "
        "or mirror https://github.com/example/ctf-mirror/releases/download/v1/handout.zip.\n"
        '<a href="https://mega.nz/file/demo456#key">Mega Mirror</a>\n'
        "Native link should be skipped: https://ctf.example.invalid/files/abc/local.bin\n"
        "Duplicate link: https://drive.google.com/file/d/demo123/view"
    )
    links = extract_external_links(
        desc,
        connection_info="https://challenge.example.invalid:8443",
        base_url="https://ctf.example.invalid",
    )
    assert links == [
        "https://drive.google.com/file/d/demo123/view",
        "https://github.com/example/ctf-mirror/releases/download/v1/handout.zip",
        "https://mega.nz/file/demo456#key",
        "https://challenge.example.invalid:8443",
    ]
