"""Unit tests for root & per-challenge README.md generation and negative constraints."""
from __future__ import annotations

import re

from ctfd_scrawl.ctfd_client import normalize_base_url, redact_secret
from ctfd_scrawl.markdown_gen import render_challenge_readme, render_root_readme
from ctfd_scrawl.models import ArchivedChallenge, ChallengeRecord, HintRecord, SavedAttachment

FORBIDDEN_SOCIAL_RE = re.compile(
    r"\b(?:solves|solve\s+count|likes|upvotes?|downvotes?|ratings?)\b",
    re.IGNORECASE,
)


def test_challenge_and_root_readme_include_required_fields_and_omit_forbidden_metrics() -> None:
    record = ChallengeRecord(
        challenge_id=7,
        name="RSA: Padding Oracle?",
        category="Crypto",
        value=450,
        challenge_type="dynamic",
        author="AliceDemo",
        solved_by_me=True,
        description="Decrypt the ciphertext from the oracle.",
        connection_info="nc crypto.example.invalid 1337",
        tags=("rsa", "oracle"),
        hints=(
            HintRecord(hint_id=11, cost=25, content="Check the Bleichenbacher bounds.", title="First Nudge"),
            HintRecord(hint_id=12, cost=50, content=None),
        ),
        file_urls=("/files/abc/server.py",),
    )
    attachments = (
        SavedAttachment(
            original_name="server.py",
            saved_name="RSA： Padding Oracle？.tar.gz",
            storage_mode="tar_gz",
            size_bytes=512,
            sha256="a" * 64,
        ),
    )
    ext_links = ("https://github.com/example/repo/blob/main/spec.pdf",)

    chal_md = render_challenge_readme(record, attachments, ext_links)
    for expected in (
        "# RSA: Padding Oracle?",
        "**Challenge Name**",
        "**Category** | Crypto",
        "**Point Value** | 450",
        "**Challenge Type** | dynamic",
        "**Author** | AliceDemo",
        "**Solved Status** | Solved",
        "## Description",
        "Decrypt the ciphertext from the oracle.",
        "## Connection Info",
        "nc crypto.example.invalid 1337",
        "## Tags",
        "`rsa`, `oracle`",
        "## Hints",
        "Cost: 25 pts",
        "Check the Bleichenbacher bounds.",
        "Cost: 50 pts",
        "_(Locked)_",
        "## Attachments",
        "server.py",
        "## External Links",
        "https://github.com/example/repo/blob/main/spec.pdf",
    ):
        assert expected in chal_md

    # Strict negative constraint: zero likes, upvotes, downvotes, ratings, or solve counts.
    assert FORBIDDEN_SOCIAL_RE.search(chal_md) is None

    archived = ArchivedChallenge(
        record=record,
        category_dir="crypto",
        challenge_dir="RSA： Padding Oracle？",
        relative_dir="crypto/RSA： Padding Oracle？",
        attachments=attachments,
        external_links=ext_links,
    )
    root_md = render_root_readme(
        "DemoCTF-2026",
        "https://ctf.example.invalid",
        "2026-12-07T10:00:00Z",
        [archived],
    )
    assert "# DemoCTF-2026" in root_md
    assert "https://ctf.example.invalid" in root_md
    assert "2026-12-07T10:00:00Z" in root_md
    assert "**Total Categories:** 1" in root_md
    assert "**Total Challenges:** 1" in root_md
    assert "RSA: Padding Oracle?" in root_md
    assert FORBIDDEN_SOCIAL_RE.search(root_md) is None


def test_url_normalization_and_secret_redaction() -> None:
    assert normalize_base_url("https://ctf.example.invalid/") == "https://ctf.example.invalid"
    assert (
        normalize_base_url("https://ctf.example.invalid/challenges#Web-42")
        == "https://ctf.example.invalid"
    )
    assert (
        normalize_base_url("https://ctf.example.invalid/api/v1/challenges/")
        == "https://ctf.example.invalid"
    )
    assert (
        normalize_base_url("https://ctf.example.invalid/event2026/challenges/")
        == "https://ctf.example.invalid/event2026"
    )

    sample_credential = "demo-ctfd-credential-sample-value"
    leaked = f"GET failed with Authorization: Token {sample_credential} and raw {sample_credential}"
    redacted = redact_secret(leaked, sample_credential)
    assert sample_credential not in redacted
    assert "[REDACTED]" in redacted
