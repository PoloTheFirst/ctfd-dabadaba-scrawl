"""Headless PySide6 GUI instantiation, 1280x800 layout sanity, and mock crawl tests."""

from __future__ import annotations

import os
import time
from pathlib import Path

import pytest
from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QApplication, QLineEdit

from ctfd_scrawl import __version__, __version_code__
from ctfd_scrawl.gui.main_window import MainWindow, format_ui_inline_text
from ctfd_scrawl.secrets import KeyringStore
from test_ctfd_e2e_mock import BAD_CREDENTIAL, VALID_CREDENTIAL, _start_mock_servers

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


class _MemoryOnlyKeyring(KeyringStore):
    """Isolated keyring stub so GUI tests never touch the host desktop keyring."""

    def __init__(self) -> None:
        super().__init__()
        self._data: dict[str, str] = {}

    def is_available(self) -> bool:
        return False


@pytest.fixture(scope="module")
def qt_app() -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    assert isinstance(app, QApplication)
    return app


def _spin_until(app: QApplication, predicate, timeout: float = 10.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        app.processEvents()
        if predicate():
            return True
        time.sleep(0.02)
    return False


def test_gui_1280x800_layout_invariants_and_banner_hygiene(qt_app: QApplication) -> None:
    window = MainWindow(keyring_store=_MemoryOnlyKeyring(), base_backoff_seconds=0.01)
    try:
        window.resize(1280, 800)
        window.show()
        qt_app.processEvents()

        # Verify zero right-edge clipping across primary interactive controls.
        for widget in (
            window.theme_combo,
            window.setup_button,
            window.url_input,
            window.folder_input,
            window.browse_button,
            window.api_key_input,
            window.clear_keyring_button,
            window.start_button,
            window.cancel_button,
            window.progress_bar,
            window.challenge_table,
            window.log_view,
        ):
            right_edge = widget.mapTo(window, QPoint(widget.width(), 0)).x()
            assert right_edge <= window.width(), f"Widget {widget.objectName()} clipped right edge"

        # Verify table columns have zero crush and zero horizontal scrollbar overflow at 1280x800.
        col_widths = [window.challenge_table.columnWidth(c) for c in range(4)]
        assert col_widths[0] >= 120  # Category
        assert col_widths[1] >= 200  # Challenge (stretch)
        assert col_widths[2] >= 115  # Status
        assert col_widths[3] >= 75  # Files
        assert window.challenge_table.horizontalScrollBar().maximum() == 0

        # Verify password masking by default and toggle.
        assert window.api_key_input.echoMode() == QLineEdit.EchoMode.Password
        window.toggle_key_button.setChecked(True)
        assert window.api_key_input.echoMode() == QLineEdit.EchoMode.Normal
        window.toggle_key_button.setChecked(False)
        assert window.api_key_input.echoMode() == QLineEdit.EchoMode.Password

        # Verify live URL normalization preview.
        window.url_input.setText("https://ctf.example.invalid/challenges/")
        assert window.url_preview_label.text() == "https://ctf.example.invalid/api/v1"

        # Verify inline formatting strips raw backticks and protects CLI flags from mid-flag breaks.
        formatted = format_ui_inline_text("Run `atelier-daemon scan-secrets --all` on `docs/README.md`")
        assert "`" not in formatted
        assert "\u2011\u2011all" in formatted

        # Verify banner deduplication and calm info vs actionable crit visual separation.
        window.banner.show_message("warn", "Duplicate line\nDuplicate line")
        assert window.banner.isVisible()
        assert window.banner.text == "Duplicate line"
        assert window.banner.severity == "warn"
        window.banner.show_message("crit", "Authentication failed")
        assert window.banner.severity == "crit"

        # Verify header version pill renders both semver and 7-digit internal version code.
        assert window.version_pill.text() == f"v{__version__} ({__version_code__})"

        # Verify Parchment & Mahogany theme switching succeeds cleanly.
        assert window.apply_theme("parchment") == "parchment"
        assert window.apply_theme("mahogany") == "mahogany"
    finally:
        window.close()
        qt_app.processEvents()


def test_gui_end_to_end_crawl_and_secret_redaction(qt_app: QApplication, tmp_path: Path) -> None:
    ctfd_srv, cdn_srv, _ = _start_mock_servers()
    base_url = f"http://127.0.0.1:{ctfd_srv.server_address[1]}"
    window = MainWindow(keyring_store=_MemoryOnlyKeyring(), base_backoff_seconds=0.01)
    try:
        window.resize(1280, 800)
        window.show()
        qt_app.processEvents()

        # 1. Valid crawl completes and populates table + banner without leaking API key.
        window.url_input.setText(f"{base_url}/challenges")
        window.folder_input.setText("GuiCrawlDemo")
        window.path_input.setText(str(tmp_path))
        window.api_key_input.setText(VALID_CREDENTIAL)

        assert window.start_crawl() is True
        finished = _spin_until(qt_app, lambda: window.start_button.isEnabled(), timeout=10.0)
        assert finished is True
        assert window.challenge_table.rowCount() == 4  # 3 archived + 1 locked
        assert (tmp_path / "GuiCrawlDemo" / "README.md").is_file()
        assert VALID_CREDENTIAL not in window.log_view.toPlainText()
        assert VALID_CREDENTIAL not in window.banner.text

        # 2. Invalid token surfaces clean critical banner and never exposes token in log/banner.
        window.api_key_input.setText(BAD_CREDENTIAL)
        assert window.start_crawl() is True
        finished_bad = _spin_until(qt_app, lambda: window.start_button.isEnabled(), timeout=10.0)
        assert finished_bad is True
        assert window.banner.isVisible()
        assert window.banner.severity == "crit"
        assert "/login" in window.banner.text.lower()
        assert BAD_CREDENTIAL not in window.log_view.toPlainText()
        assert BAD_CREDENTIAL not in window.banner.text
    finally:
        window.close()
        qt_app.processEvents()
        ctfd_srv.shutdown()
        cdn_srv.shutdown()
        ctfd_srv.server_close()
        cdn_srv.server_close()
