"""Unit tests for Discord upload, channel/thread naming, and Markdown escaping helpers."""
from __future__ import annotations

import re

from ctfd_scrawl.discord_compat import (
    DISCORD_MAX_NAME_LEN,
    discord_attachment_filename,
    escape_discord_markdown,
    format_discord_channel_name,
    format_discord_thread_name,
)


def test_discord_attachment_filename_is_ascii_and_collision_free() -> None:
    assert discord_attachment_filename("clean_handout-1.tar.gz") == "clean_handout-1.tar.gz"

    a = discord_attachment_filename("a:b.txt")
    b = discord_attachment_filename("a*b.txt")
    assert a != b
    for item in (a, b):
        assert item.endswith(".txt")
        assert len(item) <= DISCORD_MAX_NAME_LEN
        assert re.fullmatch(r"[A-Za-z0-9._-]+", item)

    non_ascii = discord_attachment_filename("／／／挑戰.tar.gz")
    assert non_ascii.endswith(".tar.gz")
    assert non_ascii.startswith("file_")
    assert re.fullmatch(r"[A-Za-z0-9._-]+", non_ascii)

    hidden = discord_attachment_filename(".env.tar.gz")
    assert not hidden.startswith(".")
    assert hidden.endswith(".tar.gz")


def test_discord_thread_and_channel_formatting() -> None:
    thread = format_discord_thread_name("Crypto", "RSA Warmup: Part 1")
    assert thread == "crypto - rsa warmup: part 1"
    assert len(thread) <= DISCORD_MAX_NAME_LEN

    long_thread_a = format_discord_thread_name("Web", "x" * 120 + "1")
    long_thread_b = format_discord_thread_name("Web", "x" * 120 + "2")
    assert len(long_thread_a) <= DISCORD_MAX_NAME_LEN
    assert long_thread_a != long_thread_b

    channel = format_discord_channel_name("Reverse Engineering", "CrackMe++ (v2)")
    assert channel == "reverse-engineering-crackme-v2"
    assert re.fullmatch(r"[a-z0-9_-]+", channel)
    assert len(channel) <= DISCORD_MAX_NAME_LEN

    long_ch_a = format_discord_channel_name("Pwn", "a" * 130 + "1")
    long_ch_b = format_discord_channel_name("Pwn", "a" * 130 + "2")
    assert len(long_ch_a) <= DISCORD_MAX_NAME_LEN
    assert long_ch_a != long_ch_b


def test_escape_discord_markdown_escapes_all_control_chars() -> None:
    raw = r"path\to *bold* _italic_ ~strike~ `code` ||spoiler|| > quote"
    escaped = escape_discord_markdown(raw)
    assert escaped == (
        r"path\\to \*bold\* \_italic\_ \~strike\~ \`code\` \|\|spoiler\|\| \> quote"
    )
