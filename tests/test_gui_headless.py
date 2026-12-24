"""Headless PySide6 GUI instantiation, 1280x800 layout sanity, and mock crawl tests."""

from __future__ import annotations

import os
import threading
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


def test_cancel_requests_a_stop_before_a_worker_runs(qt_app: QApplication) -> None:
    window = MainWindow(keyring_store=_MemoryOnlyKeyring())
    try:
        window._cancel_event = threading.Event()
        window._set_running_state(True)
        window.cancel_button.click()
        qt_app.processEvents()
        assert window._cancel_event.is_set()
        assert not window.cancel_button.isEnabled()
        assert window._thread is None
    finally:
        window.close()


def test_clean_export_preview_and_cancelled_confirmation_keep_existing_folder(
    qt_app: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from PySide6.QtWidgets import QMessageBox

    window = MainWindow(keyring_store=_MemoryOnlyKeyring())
    try:
        window.path_input.setText(str(tmp_path))
        window.folder_input.setText("Demo")
        assert "Create Demo/README.md" in window.destination_hint.text()
        assert not list(tmp_path.iterdir())
        (tmp_path / "Demo").mkdir()
        index = tmp_path / "Demo/README.md"
        index.write_text("old")
        window.api_key_input.setText(VALID_CREDENTIAL)
        window.url_input.setText("https://example.invalid")
        window.overwrite_radio.click()
        assert "Replace entire folder" in window.destination_hint.text()

        def decline(dialog):
            assert dialog.defaultButton() == dialog.button(QMessageBox.StandardButton.Cancel)
            assert "Demo" in dialog.text()
            return QMessageBox.StandardButton.Cancel

        monkeypatch.setattr(QMessageBox, "exec", decline)
        assert not window.start_crawl()
        assert window._thread is None
        assert index.read_text() == "old"
        assert VALID_CREDENTIAL not in window.destination_hint.text()
    finally:
        window.close()


@pytest.mark.parametrize("closing", [False, True])
def test_cancel_in_flight_before_first_response_preserves_existing_export(
    qt_app: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, closing: bool
) -> None:
    from PySide6.QtWidgets import QMessageBox

    from ctfd_scrawl.ctfd_client import CrawlCancelledError, CTFdClient

    started = threading.Event()

    def wait_for_cancel(client):
        started.set()
        assert client._cancel_event.wait(timeout=5)
        raise CrawlCancelledError

    monkeypatch.setattr(CTFdClient, "list_challenges", wait_for_cancel)
    monkeypatch.setattr(QMessageBox, "exec", lambda self: QMessageBox.StandardButton.Yes)
    root = tmp_path / "Old"
    root.mkdir()
    index = root / "README.md"
    index.write_text("original")
    window = MainWindow(keyring_store=_MemoryOnlyKeyring())
    try:
        window.show()
        window.path_input.setText(str(tmp_path))
        window.folder_input.setText("Old")
        window.api_key_input.setText(VALID_CREDENTIAL)
        window.url_input.setText("https://example.invalid")
        window.overwrite_radio.click()
        assert window.start_crawl()
        assert _spin_until(qt_app, started.is_set)
        assert index.read_text() == "original"
        if closing:
            assert not window.close()
        else:
            window.cancel_button.click()
        assert _spin_until(qt_app, lambda: window._thread is None and window.isVisible() != closing)
        assert window.start_button.isEnabled() and not window.cancel_button.isEnabled()
        assert window.banner.severity == "warn"
        assert "unchanged" in window.banner.text and window.progress_bar.maximum() == 100
        assert window._cancel_event is None and window._active_secret == ""
        assert index.read_text() == "original" and list(tmp_path.iterdir()) == [root]
    finally:
        window.close()


def test_compact_banner_preserves_field_spacing_in_both_themes(qt_app: QApplication) -> None:
    window = MainWindow(keyring_store=_MemoryOnlyKeyring())
    try:
        window.resize(960, 640)
        window.show()
        window.banner.show_message("info", "Local preview")
        for theme in ("parchment", "mahogany"):
            window.apply_theme(theme)
            qt_app.processEvents()
            for upper, lower in (
                (window.folder_input, window.path_input),
                (window.url_input, window.api_key_input),
                (window.path_input, window.overwrite_radio),
                (window.api_key_input, window.save_keyring_checkbox),
            ):
                bottom = upper.mapTo(window, QPoint(0, upper.height())).y()
                top = lower.mapTo(window, QPoint(0, 0)).y()
                assert top - bottom >= 4
            assert window.start_button.height() >= 36
    finally:
        window.close()


def test_theme_roles_keep_keyboard_focus_and_readable_progress(qt_app: QApplication) -> None:
    from ctfd_scrawl.gui.theme import build_stylesheet, load_theme_tokens

    window = MainWindow(keyring_store=_MemoryOnlyKeyring())
    try:
        window.show()
        for name in ("parchment", "mahogany"):
            window.apply_theme(name)
            tokens = load_theme_tokens(name)
            sheet = build_stylesheet(tokens)
            assert tokens["buttonRadius"] in sheet
            assert tokens["inputRadius"] in sheet
            assert tokens["bodyFont"] in sheet
            window.folder_input.setFocus()
            qt_app.processEvents()
            assert window.focusWidget() is window.folder_input
            window._on_progress_updated(0, 0, "Preparing")
            assert window.status_label.text() == "Preparing"
            window._on_progress_updated(3, 5, "Writing")
            assert window.progress_bar.value() == 3
            assert "%" in window.progress_bar.format()
    finally:
        window.close()


@pytest.mark.parametrize("theme", ["parchment", "mahogany"])
@pytest.mark.parametrize(("width", "height"), [(960, 640), (1280, 800)])
def test_export_workspace_layout(qt_app: QApplication, theme: str, width: int, height: int) -> None:
    window = MainWindow(keyring_store=_MemoryOnlyKeyring())
    try:
        window.resize(width, height)
        window.apply_theme(theme)
        window.show()
        qt_app.processEvents()

        def origin(widget):
            return widget.mapTo(window, QPoint(0, 0))

        assert origin(window.folder_input).x() > origin(window.url_input).x() + window.url_input.width()
        assert origin(window.url_input).y() == origin(window.folder_input).y()
        assert origin(window.api_key_input).y() == origin(window.path_input).y()
        assert origin(window.log_view).x() > origin(window.challenge_table).x()
        assert window._form_scroll.verticalScrollBar().maximum() == 0
        assert window._form_scroll.horizontalScrollBar().maximum() == 0
        assert not window._form_scroll.isAncestorOf(window.cancel_button)
        window.banner.show_message("warn", "Check the destination before starting.")
        qt_app.processEvents()
        for widget in (window.start_button, window.cancel_button, window.forget_button, window.log_view):
            assert window.rect().contains(widget.mapTo(window, widget.rect().bottomRight()))
        assert window.api_key_input.echoMode() == QLineEdit.EchoMode.Password
    finally:
        window.close()
        qt_app.processEvents()
