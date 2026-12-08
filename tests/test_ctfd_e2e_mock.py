"""Isolated local mock CTFd HTTP server end-to-end tests."""
from __future__ import annotations

import gzip
import io
import json
import re
import tarfile
import threading
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

import pytest

from ctfd_scrawl.crawler import crawl_ctfd
from ctfd_scrawl.ctfd_client import (
    AuthenticationError,
    CTFdClient,
    PermissionDeniedError,
)
from ctfd_scrawl.models import CrawlConfig, SyncMode
from ctfd_scrawl.transliteration import decode_bijective

VALID_CREDENTIAL = "demo-valid-credential-fixture"
TEAMLESS_CREDENTIAL = "demo-teamless-credential-fixture"
BAD_CREDENTIAL = "demo-expired-credential-fixture"

FORBIDDEN_METRICS_RE = re.compile(
    r"\b(?:solves|solve\s+count|likes|upvotes?|downvotes?|ratings?)\b",
    re.IGNORECASE,
)


def _make_zip_bytes(member_name: str, payload: bytes) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(member_name, payload)
    return buf.getvalue()


def _make_targz_bytes(member_name: str, payload: bytes) -> bytes:
    buf = io.BytesIO()
    with (
        gzip.GzipFile(filename="", mode="wb", mtime=0, fileobj=buf) as gz,
        tarfile.open(fileobj=gz, mode="w|") as tar,
    ):
        info = tarfile.TarInfo(member_name)
        info.size = len(payload)
        tar.addfile(info, io.BytesIO(payload))
    return buf.getvalue()


class _MockCTFdState:
    def __init__(self, cdn_port: int) -> None:
        self.cdn_port = cdn_port
        self.rate_limit_hits = 0
        self.file_requests: list[str] = []
        self.cdn_auth_headers: list[str | None] = []

        self.zip_bytes = _make_zip_bytes("inner.txt", b"already zipped content")
        self.collision_targz_bytes = _make_targz_bytes("prepacked.txt", b"keep me intact")

        # Note: deliberately include forbidden fields (solves, likes, upvotes, downvotes, ratings)
        # to prove they NEVER appear in any generated README.md.
        self.challenges: dict[int, dict[str, Any]] = {
            1: {
                "id": 1,
                "name": "Alpha",
                "category": "Web",
                "value": 200,
                "type": "standard",
                "author": "AuthorOne",
                "solved_by_me": True,
                "solves": 88,
                "likes": 19,
                "upvotes": 17,
                "downvotes": 2,
                "rating": 4.9,
                "ratings": {"up": 17, "down": 2},
                "description": (
                    "Inspect the source and external handout at "
                    "https://drive.google.com/file/d/demo-alpha/view."
                ),
                "connection_info": "https://alpha.example.invalid",
                "tags": [{"value": "http"}, "warmup"],
                "hints": [{"id": 101, "cost": 10}, {"id": 102, "cost": 50}],
                "files": [
                    "/files/hash1/Alpha.tar.gz",  # collides with default bundle name!
                    "/files/hash2/chal.py",       # uncompressed -> Alpha_files.tar.gz
                    "/files/hash3/redirected.zip",  # cross-origin redirect to CDN!
                ],
            },
            2: {
                "id": 2,
                "name": "CON",  # Windows reserved device name!
                "category": "Misc / Special",
                "value": 150,
                "type": "dynamic",
                "attribution": "AuthorTwo",
                "solved_by_me": False,
                "solves": 12,
                "likes": 4,
                "description": "Adversarial Windows reserved challenge name.",
                "connection_info": None,
                "tags": ["windows"],
                "hints": [],
                "files": ["/files/hash4/notes.txt"],
            },
            3: {
                "id": 3,
                "name": 'pwn/fmt:*?"<>| .',  # All forbidden chars + trailing space/dot!
                "category": "PWN",
                "value": 500,
                "type": "standard",
                "solved_by_me": False,
                "solves": 3,
                "description": "Contains extensionless gzip file.",
                "connection_info": "nc pwn.example.invalid 9000",
                "tags": [],
                "hints": [],
                "files": ["/files/hash5/magic_blob"],
            },
            4: {
                "id": 4,
                "name": "LockedBoss",
                "category": "Crypto",
                "value": 900,
                "type": "standard",
                "solved_by_me": False,
                "solves": 0,
                "description": "Locked behind prerequisites.",
            },
        }
        self.hints: dict[int, dict[str, Any]] = {
            101: {"id": 101, "cost": 10, "content": "Look at the response headers.", "title": "Hint 1"},
            # Hint 102 returns 403 (locked)
        }


def _start_mock_servers() -> tuple[ThreadingHTTPServer, ThreadingHTTPServer, _MockCTFdState]:
    cdn_state_holder: dict[str, _MockCTFdState] = {}

    class CdnHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            return

        def do_GET(self) -> None:
            state = cdn_state_holder["state"]
            state.cdn_auth_headers.append(self.headers.get("Authorization"))
            data = state.zip_bytes
            self.send_response(200)
            self.send_header("Content-Type", "application/zip")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    cdn_server = ThreadingHTTPServer(("127.0.0.1", 0), CdnHandler)
    state = _MockCTFdState(cdn_server.server_address[1])
    cdn_state_holder["state"] = state

    class CTFdHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            return

        def _send_json(self, status: int, payload: dict[str, Any], extra_headers: dict[str, str] | None = None) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            for k, v in (extra_headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            auth = self.headers.get("Authorization", "")
            parts = urlsplit(self.path)
            path = parts.path
            query = parse_qs(parts.query)

            if auth == f"Token {BAD_CREDENTIAL}":
                self.send_response(302)
                self.send_header("Location", "/login?next=/api/v1/challenges")
                self.end_headers()
                return

            if auth == f"Token {TEAMLESS_CREDENTIAL}":
                self._send_json(403, {"success": False, "errors": {"team": "You must be on a team"}})
                return

            if auth != f"Token {VALID_CREDENTIAL}":
                self.send_response(401)
                self.end_headers()
                return

            # Simulate 429 rate-limit once on /api/v1/challenges
            if path == "/api/v1/challenges":
                if state.rate_limit_hits == 0:
                    state.rate_limit_hits += 1
                    self._send_json(429, {"success": False}, extra_headers={"Retry-After": "0"})
                    return
                page = int(query.get("page", ["1"])[0])
                all_ids = [1, 2, 3, 4]
                chunk = all_ids[:2] if page == 1 else all_ids[2:]
                rows = [
                    {
                        "id": cid,
                        "name": state.challenges[cid]["name"],
                        "category": state.challenges[cid]["category"],
                        "value": state.challenges[cid]["value"],
                        "type": state.challenges[cid]["type"],
                        "solved_by_me": state.challenges[cid]["solved_by_me"],
                        "solves": state.challenges[cid]["solves"],
                    }
                    for cid in chunk
                ]
                self._send_json(
                    200,
                    {
                        "success": True,
                        "data": rows,
                        "meta": {"pagination": {"page": page, "pages": 2, "next": 2 if page == 1 else None}},
                    },
                )
                return

            if path.startswith("/api/v1/challenges/"):
                cid = int(path.rsplit("/", 1)[-1])
                if cid == 4:
                    self._send_json(403, {"success": False, "message": "Prerequisite not solved"})
                    return
                self._send_json(200, {"success": True, "data": state.challenges[cid]})
                return

            if path.startswith("/api/v1/hints/"):
                hid = int(path.rsplit("/", 1)[-1])
                if hid in state.hints:
                    self._send_json(200, {"success": True, "data": state.hints[hid]})
                else:
                    self._send_json(403, {"success": False})
                return

            if path.startswith("/files/"):
                state.file_requests.append(path)
                if path.endswith("Alpha.tar.gz"):
                    data = state.collision_targz_bytes
                elif path.endswith("chal.py"):
                    data = b"print('uncompressed python source')\n"
                elif path.endswith("redirected.zip"):
                    self.send_response(302)
                    self.send_header(
                        "Location", f"http://127.0.0.1:{state.cdn_port}/signed/redirected.zip"
                    )
                    self.end_headers()
                    return
                elif path.endswith("notes.txt"):
                    data = b"notes for CON challenge\n"
                elif path.endswith("magic_blob"):
                    # GZIP-compressed file with NO compressed extension!
                    data = gzip.compress(b"compressed magic payload", mtime=0)
                else:
                    self.send_response(404)
                    self.end_headers()
                    return

                self.send_response(200)
                self.send_header("Content-Type", "application/octet-stream")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return

            self.send_response(404)
            self.end_headers()

    ctfd_server = ThreadingHTTPServer(("127.0.0.1", 0), CTFdHandler)
    for srv in (cdn_server, ctfd_server):
        threading.Thread(target=srv.serve_forever, daemon=True).start()
    return ctfd_server, cdn_server, state


@pytest.fixture
def mock_ctfd():
    ctfd_srv, cdn_srv, state = _start_mock_servers()
    try:
        yield f"http://127.0.0.1:{ctfd_srv.server_address[1]}", state
    finally:
        ctfd_srv.shutdown()
        cdn_srv.shutdown()
        ctfd_srv.server_close()
        cdn_srv.server_close()


def test_e2e_crawl_archiving_collisions_incremental_and_negative_constraints(
    mock_ctfd: tuple[str, _MockCTFdState],
    tmp_path: Path,
) -> None:
    base_url, state = mock_ctfd
    logs: list[str] = []

    config = CrawlConfig(
        base_url=f"{base_url}/challenges/",  # test URL normalization in E2E
        folder_name="DemoEvent-2026",
        stored_path=tmp_path,
        credential=VALID_CREDENTIAL,
        sync_mode=SyncMode.INCREMENTAL,
    )
    with CTFdClient(config.base_url, config.credential, base_backoff_seconds=0.01, on_log=logs.append) as client:
        summary = crawl_ctfd(config, client=client, on_log=logs.append)

    assert summary.cancelled is False
    assert summary.challenges_archived == 3
    assert summary.challenges_skipped == 1  # LockedBoss skipped cleanly
    assert summary.categories_count == 3
    assert state.rate_limit_hits == 1
    # Cross-origin CDN redirect MUST NOT receive Authorization header!
    assert state.cdn_auth_headers == [None]

    root = tmp_path / "DemoEvent-2026"
    root_readme = (root / "README.md").read_text(encoding="utf-8")
    assert base_url in root_readme
    assert FORBIDDEN_METRICS_RE.search(root_readme) is None

    # 1. Challenge "Alpha": compressed Alpha.tar.gz kept intact, chal.py bundled as Alpha_files.tar.gz, redirected.zip kept as-is
    alpha_dir = root / "web" / "Alpha"
    assert (alpha_dir / "Alpha.tar.gz").is_file()
    assert (alpha_dir / "Alpha_files.tar.gz").is_file()
    assert (alpha_dir / "redirected.zip").is_file()
    with tarfile.open(alpha_dir / "Alpha.tar.gz", "r:gz") as orig_tar:
        assert orig_tar.getnames() == ["prepacked.txt"]
    with tarfile.open(alpha_dir / "Alpha_files.tar.gz", "r:gz") as bundle_tar:
        assert bundle_tar.getnames() == ["chal.py"]

    alpha_md = (alpha_dir / "README.md").read_text(encoding="utf-8")
    assert "AuthorOne" in alpha_md
    assert "Look at the response headers." in alpha_md
    assert "_(Locked)_" in alpha_md
    assert "https://drive.google.com/file/d/demo-alpha/view" in alpha_md
    assert FORBIDDEN_METRICS_RE.search(alpha_md) is None

    # 2. Challenge "CON": Windows reserved name safely prefixed and reversible; category lowercased
    con_dir = root / "misc ／ special" / "␛WCON"
    assert con_dir.is_dir()
    assert decode_bijective(con_dir.name) == "CON"
    assert (con_dir / "␛WCON.tar.gz").is_file()
    con_md = (con_dir / "README.md").read_text(encoding="utf-8")
    assert "AuthorTwo" in con_md
    assert FORBIDDEN_METRICS_RE.search(con_md) is None

    # 3. Challenge with all forbidden chars + extensionless gzip file kept as-is via magic bytes
    pwn_dirs = list((root / "pwn").iterdir())
    assert len(pwn_dirs) == 1
    assert decode_bijective(pwn_dirs[0].name) == 'pwn/fmt:*?"<>| .'
    assert (pwn_dirs[0] / "magic_blob").is_file()  # kept as-is via gzip magic bytes!

    # 4. Incremental sync skips re-downloading existing files
    downloads_before = len(state.file_requests)
    with CTFdClient(config.base_url, config.credential, base_backoff_seconds=0.01) as client:
        summary2 = crawl_ctfd(config, client=client)
    assert summary2.challenges_archived == 3
    assert len(state.file_requests) == downloads_before  # ZERO redundant downloads!

    # 5. Clean overwrite re-downloads fresh
    overwrite_cfg = CrawlConfig(
        base_url=base_url,
        folder_name="DemoEvent-2026",
        stored_path=tmp_path,
        credential=VALID_CREDENTIAL,
        sync_mode=SyncMode.OVERWRITE,
    )
    with CTFdClient(overwrite_cfg.base_url, overwrite_cfg.credential, base_backoff_seconds=0.01) as client:
        summary3 = crawl_ctfd(overwrite_cfg, client=client)
    assert summary3.challenges_archived == 3
    assert len(state.file_requests) > downloads_before

    # Verify API key never leaked into any log line
    assert all(VALID_CREDENTIAL not in line for line in logs)


def test_e2e_auth_redirect_and_teamless_errors(
    mock_ctfd: tuple[str, _MockCTFdState],
    tmp_path: Path,
) -> None:
    base_url, _ = mock_ctfd

    # Bad token -> 302 /login -> AuthenticationError (no JSONDecodeError) and token redacted
    bad_cfg = CrawlConfig(base_url=base_url, folder_name="Bad", stored_path=tmp_path, credential=BAD_CREDENTIAL)
    with pytest.raises(AuthenticationError) as auth_exc:
        crawl_ctfd(bad_cfg)
    assert "/login" in str(auth_exc.value).lower()
    assert BAD_CREDENTIAL not in str(auth_exc.value)

    # Teamless token -> 403 team error -> PermissionDeniedError
    team_cfg = CrawlConfig(
        base_url=base_url, folder_name="Teamless", stored_path=tmp_path, credential=TEAMLESS_CREDENTIAL
    )
    with pytest.raises(PermissionDeniedError) as team_exc:
        crawl_ctfd(team_cfg)
    assert "team" in str(team_exc.value).lower()
    assert TEAMLESS_CREDENTIAL not in str(team_exc.value)
