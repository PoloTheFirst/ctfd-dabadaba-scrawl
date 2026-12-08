"""Memory-only default credential helper with optional OS Secret Service / KWallet keyring."""
from __future__ import annotations

from . import APP_ID

try:
    import keyring
    from keyring.errors import KeyringError
except Exception:  # pragma: no cover - defensive import guard
    keyring = None  # type: ignore[assignment]
    KeyringError = Exception  # type: ignore[assignment,misc]


class KeyringStore:
    """Opt-in wrapper around OS Secret Service / KWallet for CTFd API keys.

    Never writes plaintext credentials to disk. If no OS keyring backend is
    available (for example in headless CI), all operations fail softly so the
    application continues in memory-only mode.
    """

    def __init__(self, service_name: str = APP_ID, *, portable_mode: bool = False) -> None:
        self._service_name = service_name
        self._portable_mode = portable_mode

    @property
    def portable_mode(self) -> bool:
        return self._portable_mode

    def is_available(self) -> bool:
        if self._portable_mode or keyring is None:
            return False
        try:
            backend = keyring.get_keyring()
            backend_name = type(backend).__name__.lower()
            return "fail" not in backend_name and "null" not in backend_name
        except Exception:
            return False

    def load_key(self, normalized_base_url: str) -> str | None:
        if self._portable_mode or not normalized_base_url or not self.is_available():
            return None
        try:
            return keyring.get_password(self._service_name, normalized_base_url)
        except (KeyringError, RuntimeError, OSError):
            return None

    def save_key(self, normalized_base_url: str, api_key: str) -> tuple[bool, str]:
        if self._portable_mode:
            return (
                False,
                "Portable mode disables OS keyring/Registry storage; API key kept in memory only.",
            )
        if not normalized_base_url or not api_key:
            return False, "Cannot save empty URL or API key."
        if not self.is_available():
            return False, "OS keyring backend unavailable; API key kept in memory only."
        try:
            keyring.set_password(self._service_name, normalized_base_url, api_key)
            return True, "API key saved to OS keyring."
        except (KeyringError, RuntimeError, OSError):
            return False, "OS keyring rejected write; API key kept in memory only."

    def clear_key(self, normalized_base_url: str) -> tuple[bool, str]:
        if self._portable_mode:
            return False, "Portable mode does not use OS keyring storage."
        if not normalized_base_url or not self.is_available():
            return False, "No OS keyring entry cleared."
        try:
            keyring.delete_password(self._service_name, normalized_base_url)
            return True, "Saved API key cleared from OS keyring."
        except (KeyringError, RuntimeError, OSError):
            return False, "No saved API key found in OS keyring."
