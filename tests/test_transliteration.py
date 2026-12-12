"""Unit tests for bijective cross-platform filename transliteration."""

from __future__ import annotations

import random

import pytest

from ctfd_scrawl.transliteration import (
    EMPTY_SENTINEL,
    ESC,
    FORBIDDEN_MAP,
    MAX_COMPONENT_BYTES,
    SUBSTITUTE_CHARS,
    WINDOWS_RESERVED_NAMES,
    decode_bijective,
    encode_bijective,
    is_windows_reserved_name,
    safe_category_dir_name,
    safe_challenge_dir_name,
    safe_path_component,
)


def _assert_fs_safe(encoded: str) -> None:
    assert encoded != ""
    assert encoded not in (".", "..")
    assert not encoded.endswith((".", " "))
    assert not is_windows_reserved_name(encoded)
    for ch in encoded:
        assert ch not in FORBIDDEN_MAP
        assert not (0x00 <= ord(ch) <= 0x1F or ord(ch) == 0x7F)


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "SimpleChallenge",
        "Preserve_Original-Case 123",
        ".",
        "..",
        "...",
        " ",
        "   ",
        "trailing.",
        "trailing ",
        "trailing. . ",
        "leading space",
        'a/b\\c:d*e?f"g<h>i|j',
        ESC,
        ESC + ESC,
        EMPTY_SENTINEL,
        f"{ESC}WCON",
        f"{ESC}0A",
        f"{ESC}．",
        f"{ESC}␣",
        "foo．",
        "foo．.",
        "foo.．",
        "foo␣ ",
        "foo ␣",
        "".join(sorted(SUBSTITUTE_CHARS)),
        "".join(chr(c) for c in range(0x00, 0x20)) + "\x7f",
        "日本語／テスト：★🔒",
        "CON",
        "con",
        "Con.txt",
        "PRN.tar.gz",
        "aux .txt",
        "NUL.",
        "LPT9.bin",
        "com1",
        "CON_not_reserved",
    ],
)
def test_bijective_round_trip_and_fs_safety(raw: str) -> None:
    encoded = encode_bijective(raw)
    _assert_fs_safe(encoded)
    assert decode_bijective(encoded) == raw
    assert encode_bijective(decode_bijective(encoded)) == encoded


def test_all_windows_reserved_device_names_round_trip() -> None:
    for name in sorted(WINDOWS_RESERVED_NAMES):
        for variant in (name, name.lower(), f"{name}.txt", f"{name.lower()}.tar.gz", f"{name} .log"):
            encoded = encode_bijective(variant)
            _assert_fs_safe(encoded)
            assert encoded.startswith(f"{ESC}W")
            assert decode_bijective(encoded) == variant


def test_randomized_fuzz_round_trip() -> None:
    rng = random.Random(20261207)  # noqa: S311  # Fixed seed for repeatable transliteration samples.
    alphabet = (
        list("abcXYZ019._- W E")
        + list(FORBIDDEN_MAP.keys())
        + list(SUBSTITUTE_CHARS)
        + [ESC, "\x00", "\n", "\r", "\t", "\x1f", "\x7f", "漢", "🚀"]
    )
    for _ in range(400):
        length = rng.randint(0, 48)
        sample = "".join(rng.choice(alphabet) for _ in range(length))
        encoded = encode_bijective(sample)
        _assert_fs_safe(encoded)
        assert decode_bijective(encoded) == sample


@pytest.mark.parametrize(
    "malformed",
    [
        "",
        "bad/slash",
        "bad:colon",
        "bad\x00null",
        "trailing.",
        "trailing ",
        "CON",
        "aux.txt",
        f"{ESC}",
        f"{ESC}Z",
        f"{ESC}20",  # 0x20 is printable ASCII space, not a control byte
        f"{ESC}0a",  # lowercase hex is non-canonical
        f"{ESC}Wnormal",
        "mid．dot",
        "mid␣space",
        f"{ESC}Eextra",
    ],
)
def test_decode_rejects_non_canonical_inputs(malformed: str) -> None:
    with pytest.raises(ValueError):
        decode_bijective(malformed)


def test_utf8_byte_length_guard_preserves_extensions_and_boundaries() -> None:
    long_cjk = "挑戰_" + ("漢" * 100) + ".tar.gz"
    res = safe_path_component(long_cjk, max_bytes=MAX_COMPONENT_BYTES, preserve_extension=True)
    assert res.truncated is True
    assert res.original == long_cjk
    assert res.name.endswith(".tar.gz")
    assert len(res.name.encode("utf-8")) <= MAX_COMPONENT_BYTES
    _assert_fs_safe(res.name)

    # Different long strings sharing a 240-byte prefix must produce distinct hashes.
    a = "A" * 300 + "_one.bin"
    b = "A" * 300 + "_two.bin"
    res_a = safe_path_component(a, preserve_extension=True)
    res_b = safe_path_component(b, preserve_extension=True)
    assert res_a.name != res_b.name
    assert res_a.name.endswith(".bin")
    assert res_b.name.endswith(".bin")
    assert len(res_a.name.encode("utf-8")) <= MAX_COMPONENT_BYTES


def test_category_and_challenge_casing_rules() -> None:
    cat = safe_category_dir_name("  Web / Crypto  ")
    assert cat.name == "web ／ crypto"
    assert safe_category_dir_name("   ").name == "uncategorized"

    chal = safe_challenge_dir_name("  MySQL: Injection?  ")
    assert chal.name == "MySQL： Injection？"
    assert decode_bijective(chal.name) == "MySQL: Injection?"
