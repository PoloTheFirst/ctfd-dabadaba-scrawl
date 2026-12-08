"""CTFd REST API v1 client with URL normalization, retry backoff, and secret redaction."""
from __future__ import annotations

import datetime as dt
import email.utils
import hashlib
import os
import re
import tempfile
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urljoin, urlsplit, urlunsplit

import httpx

from . import __version__
from .models import ChallengeRecord, HintRecord

_STRIP_PATH_SUFFIXES: tuple[str, ...] = (
    "/api/v1/challenges",
    "/api/v1",
    "/challenges",
    "/scoreboard",
    "/login",
    "/teams",
)
_RETRYABLE_STATUSES: frozenset[int] = frozenset({429, 502, 503, 504})
_REDIRECT_STATUSES: frozenset[int] = frozenset({301, 302, 303, 307, 308})
_AUTH_TOKEN_RE = re.compile(r"(Authorization\s*:\s*Token\s+)\S+", re.IGNORECASE)


class CTFdError(Exception):
    """Base error raised by the CTFd API client."""


class AuthenticationError(CTFdError):
    """Raised when CTFd rejects the API token or redirects to /login."""


class PermissionDeniedError(CTFdError):
    """Raised when the account lacks permission (e.g., teamless account in team mode)."""


class LockedChallengeError(CTFdError):
    """Raised when a challenge detail endpoint is locked behind prerequisites."""


class CrawlCancelledError(CTFdError):
    """Raised when the user cancels an active crawl."""


def redact_secret(text: str, secret: str) -> str:
    """Scrub the API token and raw Authorization token values from logs/errors."""
    cleaned = _AUTH_TOKEN_RE.sub(r"\1[REDACTED]", text)
    if secret:
        cleaned = cleaned.replace(secret, "[REDACTED]")
    return cleaned


def normalize_base_url(raw_url: str) -> str:
    """Normalize a user-entered CTFd URL to its competition root URL.

    Strips trailing slashes, query/fragment portions, and pasted UI/API suffixes
    such as ``/challenges`` or ``/api/v1/challenges`` while preserving any
    reverse-proxy subpath prefix.
    """
    trimmed = raw_url.strip()
    if not trimmed:
        raise ValueError("CTFd Base URL is required.")

    parsed = urlsplit(trimmed)
    scheme = parsed.scheme.lower()
    if scheme not in ("http", "https"):
        raise ValueError("CTFd Base URL must start with http:// or https://.")
    if not parsed.hostname:
        raise ValueError("CTFd Base URL must include a valid hostname.")
    if parsed.username or parsed.password:
        raise ValueError("Do not embed credentials inside the CTFd Base URL.")

    path = re.sub(r"/{2,}", "/", parsed.path).rstrip("/")
    changed = True
    while changed and path:
        changed = False
        lower_path = path.lower()
        for suffix in _STRIP_PATH_SUFFIXES:
            if lower_path.endswith(suffix):
                path = path[: len(path) - len(suffix)].rstrip("/")
                changed = True
                break

    netloc = parsed.hostname
    if ":" in netloc and not netloc.startswith("["):
        netloc = f"[{netloc}]"
    if parsed.port is not None:
        default_port = 80 if scheme == "http" else 443
        if parsed.port != default_port:
            netloc = f"{netloc}:{parsed.port}"

    return urlunsplit((scheme, netloc, path, "", ""))


def _origin_key(url: str) -> tuple[str, str, int]:
    parts = urlsplit(url)
    scheme = parts.scheme.lower()
    host = (parts.hostname or "").lower()
    port = parts.port if parts.port is not None else (443 if scheme == "https" else 80)
    return (scheme, host, port)


def _parse_retry_after(header_value: str | None, fallback: float) -> float:
    if not header_value:
        return fallback
    stripped = header_value.strip()
    try:
        delay = float(stripped)
        return max(0.0, min(delay, 30.0))
    except ValueError:
        pass
    try:
        target = email.utils.parsedate_to_datetime(stripped)
        if target.tzinfo is None:
            target = target.replace(tzinfo=dt.UTC)
        delta = (target - dt.datetime.now(dt.UTC)).total_seconds()
        return max(0.0, min(delta, 30.0))
    except (TypeError, ValueError):
        return fallback


def filename_from_file_url(file_url: str, content_disposition: str | None = None) -> str:
    """Determine the original attachment filename from headers or URL path."""
    if content_disposition:
        match_star = re.search(
            r"filename\*\s*=\s*(?:UTF-8''|utf-8'')([^;]+)", content_disposition
        )
        if match_star:
            candidate = unquote(match_star.group(1).strip().strip('"'))
            base = Path(candidate).name
            if base and base not in (".", ".."):
                return base
        match_plain = re.search(r'filename\s*=\s*"([^"]+)"|filename\s*=\s*([^;\s]+)', content_disposition)
        if match_plain:
            candidate = unquote((match_plain.group(1) or match_plain.group(2) or "").strip())
            base = Path(candidate).name
            if base and base not in (".", ".."):
                return base

    path = unquote(urlsplit(file_url).path)
    base = Path(path).name
    if base and base not in (".", ".."):
        return base
    return "attachment.bin"


class CTFdClient:
    """Thin, resilient CTFd REST API v1 client."""

    def __init__(
        self,
        base_url: str,
        credential: str,
        *,
        http_client: httpx.Client | None = None,
        cancel_event: threading.Event | None = None,
        on_log: Callable[[str], None] | None = None,
        max_retries: int = 4,
        base_backoff_seconds: float = 1.0,
    ) -> None:
        self.base_url = normalize_base_url(base_url)
        self._credential = credential.strip()
        if not self._credential:
            raise AuthenticationError("CTFd API key is required.")
        self._origin = _origin_key(self.base_url)
        self._owns_client = http_client is None
        self._client = http_client or httpx.Client(
            timeout=httpx.Timeout(30.0, connect=10.0),
            follow_redirects=False,
            trust_env=False,
        )
        self._cancel_event = cancel_event or threading.Event()
        self._on_log = on_log
        self._max_retries = max(1, max_retries)
        self._base_backoff = max(0.0, base_backoff_seconds)

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> CTFdClient:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    def _log(self, message: str) -> None:
        if self._on_log is not None:
            self._on_log(redact_secret(message, self._credential))

    def _check_cancelled(self) -> None:
        if self._cancel_event.is_set():
            raise CrawlCancelledError("Crawl cancelled by user.")

    def _sleep(self, seconds: float) -> None:
        if seconds <= 0:
            self._check_cancelled()
            return
        if self._cancel_event.wait(seconds):
            raise CrawlCancelledError("Crawl cancelled by user.")

    def _api_headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Token {self._credential}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": f"ctfd-dabadaba-scrawl/{__version__}",
        }

    def _request_json(
        self,
        endpoint: str,
        *,
        params: dict[str, Any] | None = None,
        for_challenge_detail: bool = False,
    ) -> dict[str, Any]:
        url = f"{self.base_url}{endpoint}"
        for attempt in range(self._max_retries):
            self._check_cancelled()
            try:
                response = self._client.get(url, headers=self._api_headers(), params=params)
            except (httpx.TimeoutException, httpx.NetworkError) as exc:
                safe_err = redact_secret(str(exc), self._credential)
                if attempt + 1 < self._max_retries:
                    delay = min(30.0, self._base_backoff * (2**attempt))
                    self._log(
                        f"Network error on {endpoint} ({safe_err}); retrying in {delay:.1f}s..."
                    )
                    self._sleep(delay)
                    continue
                raise CTFdError(f"Network error requesting {endpoint}: {safe_err}") from None
            except httpx.HTTPError as exc:
                safe_err = redact_secret(str(exc), self._credential)
                raise CTFdError(f"HTTP error requesting {endpoint}: {safe_err}") from None

            if response.status_code in _RETRYABLE_STATUSES:
                if attempt + 1 < self._max_retries:
                    fallback = min(30.0, self._base_backoff * (2**attempt))
                    delay = _parse_retry_after(response.headers.get("Retry-After"), fallback)
                    self._log(
                        f"HTTP {response.status_code} on {endpoint}; waiting {delay:.1f}s before retry..."
                    )
                    self._sleep(delay)
                    continue
                raise CTFdError(
                    f"CTFd returned HTTP {response.status_code} on {endpoint} after {self._max_retries} attempts."
                )

            if response.status_code in _REDIRECT_STATUSES:
                location = response.headers.get("Location", "")
                lower_loc = location.lower()
                if "/login" in lower_loc or "login" in lower_loc:
                    raise AuthenticationError(
                        "Authentication failed: CTFd redirected to /login. Check that your API key is valid and not expired."
                    )
                if "/teams" in lower_loc:
                    raise PermissionDeniedError(
                        "Access denied: CTFd redirected to team setup. Your account must join or create a team on this team-mode instance."
                    )
                raise CTFdError(
                    f"Unexpected redirect HTTP {response.status_code} on {endpoint} to {redact_secret(location, self._credential)}."
                )

            if response.status_code == 401:
                raise AuthenticationError(
                    "Authentication failed (HTTP 401): invalid or expired CTFd API key."
                )

            if response.status_code == 403:
                body_lower = response.text.lower()
                if "team" in body_lower:
                    raise PermissionDeniedError(
                        "Access denied (HTTP 403): this team-mode CTFd instance requires your account to belong to a team."
                    )
                if for_challenge_detail:
                    raise LockedChallengeError(
                        f"Challenge endpoint {endpoint} returned HTTP 403 (locked or prerequisite unmet)."
                    )
                raise PermissionDeniedError(
                    f"Access denied (HTTP 403) on {endpoint}. Check account/team permissions."
                )

            if response.status_code == 404 and for_challenge_detail:
                raise LockedChallengeError(f"Challenge endpoint {endpoint} not found or locked (HTTP 404).")

            content_type = response.headers.get("Content-Type", "").lower()
            if "text/html" in content_type:
                if "login" in response.text.lower():
                    raise AuthenticationError(
                        "Authentication failed: CTFd returned an HTML login page instead of JSON. Verify your API key."
                    )
                raise CTFdError(
                    f"Expected JSON from {endpoint}, but CTFd returned HTML (HTTP {response.status_code})."
                )

            if response.status_code >= 400:
                raise CTFdError(f"CTFd API returned HTTP {response.status_code} for {endpoint}.")

            try:
                payload = response.json()
            except ValueError as exc:
                raise CTFdError(
                    f"CTFd returned invalid JSON for {endpoint} (HTTP {response.status_code})."
                ) from exc

            if not isinstance(payload, dict):
                raise CTFdError(f"Unexpected non-object JSON payload from {endpoint}.")
            if payload.get("success") is False:
                if for_challenge_detail:
                    raise LockedChallengeError(f"Challenge endpoint {endpoint} reported success=false.")
                raise CTFdError(f"CTFd API reported failure on {endpoint}.")
            return payload

        raise CTFdError(f"Exhausted retries requesting {endpoint}.")

    def list_challenges(self) -> list[dict[str, Any]]:
        """Query ``/api/v1/challenges`` across all pages if paginated."""
        collected: list[dict[str, Any]] = []
        seen_ids: set[int] = set()
        page = 1
        while True:
            params = {"page": page} if page > 1 else None
            payload = self._request_json("/api/v1/challenges", params=params)
            rows = payload.get("data")
            if not isinstance(rows, list):
                raise CTFdError("CTFd /api/v1/challenges response missing list 'data'.")
            for row in rows:
                if isinstance(row, dict) and "id" in row:
                    cid = int(row["id"])
                    if cid not in seen_ids:
                        seen_ids.add(cid)
                        collected.append(row)

            pagination = (payload.get("meta") or {}).get("pagination")
            if isinstance(pagination, dict):
                next_page = pagination.get("next")
                pages = pagination.get("pages")
                if isinstance(next_page, int) and next_page > page:
                    page = next_page
                    continue
                if isinstance(pages, int) and page < pages:
                    page += 1
                    continue
            break
        return collected

    def get_hint(self, hint_id: int) -> HintRecord | None:
        """Fetch individual hint details via ``/api/v1/hints/{id}`` when exposed."""
        try:
            payload = self._request_json(f"/api/v1/hints/{hint_id}", for_challenge_detail=True)
        except (LockedChallengeError, CTFdError):
            return None
        data = payload.get("data")
        if not isinstance(data, dict):
            return None
        content = data.get("content")
        return HintRecord(
            hint_id=int(data.get("id", hint_id)),
            cost=int(data.get("cost") or 0),
            content=str(content) if content is not None else None,
            title=str(data["title"]) if data.get("title") else None,
        )

    def get_challenge(self, challenge_id: int, summary_row: dict[str, Any] | None = None) -> ChallengeRecord:
        """Fetch full challenge details from ``/api/v1/challenges/{id}`` and resolve hints."""
        payload = self._request_json(f"/api/v1/challenges/{challenge_id}", for_challenge_detail=True)
        data = payload.get("data")
        if not isinstance(data, dict):
            raise CTFdError(f"Challenge {challenge_id} response missing object 'data'.")
        if str(data.get("state", "")).lower() == "locked":
            raise LockedChallengeError(f"Challenge {challenge_id} is locked.")

        raw_tags = data.get("tags") or []
        tags: list[str] = []
        for item in raw_tags:
            if isinstance(item, str) and item.strip():
                tags.append(item.strip())
            elif isinstance(item, dict) and item.get("value"):
                tags.append(str(item["value"]).strip())

        hints: list[HintRecord] = []
        for raw_hint in data.get("hints") or []:
            if not isinstance(raw_hint, dict):
                continue
            hid = int(raw_hint.get("id", 0))
            cost = int(raw_hint.get("cost") or 0)
            content = raw_hint.get("content")
            title = str(raw_hint["title"]) if raw_hint.get("title") else None
            if content is None and hid > 0:
                fetched = self.get_hint(hid)
                if fetched is not None:
                    hints.append(fetched)
                    continue
            hints.append(
                HintRecord(
                    hint_id=hid,
                    cost=cost,
                    content=str(content) if content is not None else None,
                    title=title,
                )
            )

        raw_files = data.get("files") or []
        file_urls = tuple(str(f) for f in raw_files if isinstance(f, str) and f.strip())

        author_val = data.get("author") or data.get("attribution")
        if not author_val and summary_row:
            author_val = summary_row.get("author") or summary_row.get("attribution")
        author = str(author_val).strip() if author_val else None

        solved_raw = data.get("solved_by_me")
        if solved_raw is None and summary_row is not None:
            solved_raw = summary_row.get("solved_by_me")

        conn_raw = data.get("connection_info")
        connection_info = str(conn_raw).strip() if conn_raw else None

        return ChallengeRecord(
            challenge_id=int(data.get("id", challenge_id)),
            name=str(data.get("name") or f"challenge-{challenge_id}"),
            category=str(data.get("category") or "uncategorized"),
            value=data.get("value", 0),
            challenge_type=str(data.get("type") or "standard"),
            author=author,
            solved_by_me=bool(solved_raw),
            description=str(data.get("description") or ""),
            connection_info=connection_info,
            tags=tuple(tags),
            hints=tuple(hints),
            file_urls=file_urls,
        )

    def download_file(self, file_url: str, dest_dir: Path) -> tuple[Path, str, str, int]:
        """Download a native CTFd attachment to a temporary file inside ``dest_dir``.

        Strips the ``Authorization`` header whenever a redirect crosses origins.
        Returns ``(temp_file_path, original_filename, sha256_hex, size_bytes)``.
        """
        current_url = urljoin(f"{self.base_url}/", file_url.lstrip("/") if not file_url.startswith(("http://", "https://", "/")) else file_url)
        if file_url.startswith("/"):
            # Preserve any reverse-proxy prefix on base_url when CTFd emits /files/...
            base_parts = urlsplit(self.base_url)
            prefix = base_parts.path.rstrip("/")
            if prefix and not file_url.startswith(prefix + "/"):
                current_url = f"{self.base_url}{file_url}"
            else:
                current_url = urljoin(f"{base_parts.scheme}://{base_parts.netloc}/", file_url)

        for attempt in range(self._max_retries):
            self._check_cancelled()
            hop_url = current_url
            retry_requested = False

            for _hop in range(6):
                self._check_cancelled()
                headers = {
                    "User-Agent": f"ctfd-dabadaba-scrawl/{__version__}",
                    "Accept-Encoding": "identity",
                }
                if _origin_key(hop_url) == self._origin:
                    headers["Authorization"] = f"Token {self._credential}"

                try:
                    with self._client.stream("GET", hop_url, headers=headers) as response:
                        if response.status_code in _REDIRECT_STATUSES and "Location" in response.headers:
                            location = response.headers["Location"]
                            if "/login" in location.lower():
                                raise AuthenticationError(
                                    "Authentication failed while downloading attachment (redirected to /login)."
                                )
                            hop_url = urljoin(hop_url, location)
                            continue

                        if response.status_code in _RETRYABLE_STATUSES:
                            if attempt + 1 < self._max_retries:
                                fallback = min(30.0, self._base_backoff * (2**attempt))
                                delay = _parse_retry_after(response.headers.get("Retry-After"), fallback)
                                self._log(
                                    f"HTTP {response.status_code} downloading {file_url}; retrying in {delay:.1f}s..."
                                )
                                self._sleep(delay)
                                retry_requested = True
                                break
                            raise CTFdError(
                                f"Attachment download failed with HTTP {response.status_code}."
                            )

                        if response.status_code == 401:
                            raise AuthenticationError(
                                "Authentication failed (HTTP 401) while downloading attachment."
                            )
                        if response.status_code >= 400:
                            raise CTFdError(
                                f"Attachment download returned HTTP {response.status_code} for {file_url}."
                            )

                        orig_name = filename_from_file_url(
                            hop_url, response.headers.get("Content-Disposition")
                        )
                        content_type = response.headers.get("Content-Type", "").lower()
                        if "text/html" in content_type and not orig_name.lower().endswith(
                            (".html", ".htm")
                        ):
                            raise CTFdError(
                                f"Attachment {orig_name} returned HTML instead of file data."
                            )

                        dest_dir.mkdir(parents=True, exist_ok=True)
                        tmp_fd, tmp_name = tempfile.mkstemp(prefix=".dl-", dir=dest_dir)
                        staging = Path(tmp_name)
                        hasher = hashlib.sha256()
                        total_bytes = 0
                        try:
                            with os.fdopen(tmp_fd, "wb") as handle:
                                for chunk in response.iter_bytes(65536):
                                    self._check_cancelled()
                                    hasher.update(chunk)
                                    handle.write(chunk)
                                    total_bytes += len(chunk)
                            expected_len = response.headers.get("Content-Length")
                            if expected_len and expected_len.isdigit() and total_bytes != int(expected_len):
                                raise CTFdError(
                                    f"Incomplete download for {orig_name}: expected {expected_len} bytes, got {total_bytes}."
                                )
                        except BaseException:
                            staging.unlink(missing_ok=True)
                            raise

                        return staging, orig_name, hasher.hexdigest(), total_bytes
                except (httpx.TimeoutException, httpx.NetworkError) as exc:
                    safe_err = redact_secret(str(exc), self._credential)
                    if attempt + 1 < self._max_retries:
                        delay = min(30.0, self._base_backoff * (2**attempt))
                        self._log(
                            f"Network error downloading {file_url} ({safe_err}); retrying in {delay:.1f}s..."
                        )
                        self._sleep(delay)
                        retry_requested = True
                        break
                    raise CTFdError(f"Network error downloading {file_url}: {safe_err}") from None
                except httpx.HTTPError as exc:
                    safe_err = redact_secret(str(exc), self._credential)
                    raise CTFdError(f"HTTP error downloading {file_url}: {safe_err}") from None
            else:
                raise CTFdError(f"Too many redirects while downloading {file_url}.")

            if retry_requested:
                continue

        raise CTFdError(f"Exhausted retries downloading {file_url}.")


def monotonic_now() -> float:
    return time.monotonic()
