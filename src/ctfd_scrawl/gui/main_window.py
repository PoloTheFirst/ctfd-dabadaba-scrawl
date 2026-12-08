"""Main PySide6 desktop window for CTFd Dabadaba Scrawl (1280x800 layout invariant)."""
from __future__ import annotations

import re
import threading
from pathlib import Path

from PySide6.QtCore import Qt, QThread
from PySide6.QtGui import QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QSizePolicy,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .. import APP_NAME, __version__
from ..ctfd_client import normalize_base_url, redact_secret
from ..models import CrawlConfig, CrawlSummary, SyncMode
from ..paths import AppPreferences, RuntimePaths, load_preferences, save_preferences
from ..secrets import KeyringStore
from .first_run import FirstRunDialog
from .theme import (
    build_qpalette,
    build_stylesheet,
    load_theme_tokens,
    locate_repo_asset,
    resolve_effective_theme,
)
from .worker import CrawlWorker

_FLAG_TOKEN_RE = re.compile(r"(?<!\S)(--?[A-Za-z0-9][A-Za-z0-9-]*)")
_BACKTICK_RE = re.compile(r"`([^`]+)`")

_STATUS_BADGE_MAP: dict[str, str] = {
    "Archived": "✓ Archived",
    "Skipped (Synced)": "• Skipped (Synced)",
    "Locked": "🔒 Locked",
    "Partial": "⚠ Partial",
    "Error": "✕ Error",
}


def format_ui_inline_text(raw: str) -> str:
    """Render inline paths/flags cleanly: strip raw Markdown backticks and protect CLI flags."""
    cleaned = _BACKTICK_RE.sub(r"\1", raw)
    # Prevent awkward mid-flag line breaks (e.g. '--all') using non-breaking hyphen U+2011.
    return _FLAG_TOKEN_RE.sub(lambda m: m.group(1).replace("-", "\u2011"), cleaned)


class StatusBanner(QFrame):
    """Single-slot alert/notice banner preventing duplicate messages and blending severities."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("StatusBanner")
        self.setProperty("severity", "info")
        self.setVisible(False)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(10)

        self._badge = QLabel("[INFO]", self)
        self._badge.setStyleSheet("font-weight: 700;")
        self._badge.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)

        self._message = QLabel("", self)
        self._message.setWordWrap(True)
        self._message.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

        self._dismiss = QPushButton("Dismiss", self)
        self._dismiss.setFixedHeight(26)
        self._dismiss.clicked.connect(self.clear_banner)

        layout.addWidget(self._badge)
        layout.addWidget(self._message, 1)
        layout.addWidget(self._dismiss)

        self._current_key: tuple[str, str] | None = None

    @property
    def severity(self) -> str:
        return str(self.property("severity") or "info")

    @property
    def text(self) -> str:
        return self._message.text()

    def show_message(self, severity: str, message: str) -> None:
        sev = severity if severity in ("info", "ok", "warn", "crit") else "info"
        # Collapse duplicate lines inside a single banner message cleanly.
        unique_lines = list(
            dict.fromkeys(line.strip() for line in message.splitlines() if line.strip())
        )
        formatted = format_ui_inline_text(" — ".join(unique_lines))
        key = (sev, formatted)
        if self.isVisible() and self._current_key == key:
            return
        self._current_key = key

        labels = {"info": "[NOTICE]", "ok": "[DONE]", "warn": "[WARNING]", "crit": "[ERROR]"}
        self._badge.setText(labels[sev])
        self._message.setText(formatted)
        self.setProperty("severity", sev)
        self.style().unpolish(self)
        self.style().polish(self)
        self.setVisible(True)

    def clear_banner(self) -> None:
        self._current_key = None
        self._message.setText("")
        self.setVisible(False)


class MainWindow(QMainWindow):
    """Primary desktop window sized cleanly for 1280x800 (100% scale)."""

    def __init__(
        self,
        *,
        keyring_store: KeyringStore | None = None,
        base_backoff_seconds: float = 1.0,
        runtime_paths: RuntimePaths | None = None,
    ) -> None:
        super().__init__()
        self._runtime_paths = runtime_paths
        portable = runtime_paths.portable if runtime_paths is not None else False
        self._keyring = keyring_store or KeyringStore(portable_mode=portable)
        self._base_backoff = base_backoff_seconds
        self._cancel_event: threading.Event | None = None
        self._thread: QThread | None = None
        self._worker: CrawlWorker | None = None
        self._active_secret: str = ""
        self._prefs = (
            load_preferences(runtime_paths) if runtime_paths is not None else AppPreferences()
        )
        self._theme_preference: str = self._prefs.theme

        self.setWindowTitle(APP_NAME)
        self.resize(1280, 800)
        self.setMinimumSize(960, 640)

        emblem_path = locate_repo_asset("branding/source/ctfd-dabadaba-scrawl-logo.png")
        if emblem_path is not None:
            self.setWindowIcon(QIcon(str(emblem_path)))

        self._build_ui(emblem_path)
        self._bind_shortcuts()
        self._apply_preferences(self._prefs)

    def _build_ui(self, emblem_path: Path | None) -> None:
        central = QWidget(self)
        central.setObjectName("CentralRoot")
        self.setCentralWidget(central)

        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # 1. Header bar
        header = QFrame(central)
        header.setObjectName("HeaderBar")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(18, 10, 18, 10)
        header_layout.setSpacing(12)

        if emblem_path is not None:
            icon_lbl = QLabel(header)
            icon_lbl.setPixmap(QIcon(str(emblem_path)).pixmap(32, 32))
            header_layout.addWidget(icon_lbl)

        title_lbl = QLabel(APP_NAME, header)
        title_lbl.setObjectName("AppTitle")
        header_layout.addWidget(title_lbl)

        ver_pill = QLabel(f"v{__version__}", header)
        ver_pill.setObjectName("VersionPill")
        header_layout.addWidget(ver_pill)

        header_layout.addStretch(1)

        theme_lbl = QLabel("Theme:", header)
        theme_lbl.setObjectName("MutedText")
        header_layout.addWidget(theme_lbl)

        self.theme_combo = QComboBox(header)
        self.theme_combo.addItem("System", "system")
        self.theme_combo.addItem("Parchment (Light)", "parchment")
        self.theme_combo.addItem("Mahogany (Dark)", "mahogany")
        self.theme_combo.setMinimumWidth(160)
        self.theme_combo.currentIndexChanged.connect(self._on_theme_changed)
        header_layout.addWidget(self.theme_combo)

        self.setup_button = QPushButton("Setup…", header)
        self.setup_button.clicked.connect(self.open_setup_wizard)
        header_layout.addWidget(self.setup_button)
        root_layout.addWidget(header)

        # Main padded body
        body = QWidget(central)
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(16, 14, 16, 16)
        body_layout.setSpacing(12)
        root_layout.addWidget(body, 1)

        # 2. Single status/alert banner
        self.banner = StatusBanner(body)
        body_layout.addWidget(self.banner)

        # 3. Configuration card
        config_card = QFrame(body)
        config_card.setObjectName("Card")
        config_outer = QVBoxLayout(config_card)
        config_outer.setContentsMargins(16, 12, 16, 14)
        config_outer.setSpacing(10)

        cfg_heading = QLabel("Competition & Output Settings", config_card)
        cfg_heading.setObjectName("SectionTitle")
        config_outer.addWidget(cfg_heading)

        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(8)
        grid.setColumnStretch(1, 1)

        # Row 0: Base URL
        grid.addWidget(QLabel("CTFd Base URL:", config_card), 0, 0)
        self.url_input = QLineEdit(config_card)
        self.url_input.setPlaceholderText("https://ctf.example.invalid  (trailing /challenges is normalized)")
        self.url_input.textChanged.connect(self._on_url_changed)
        grid.addWidget(self.url_input, 0, 1, 1, 2)

        # Row 1: Normalized API preview
        grid.addWidget(QLabel("API Root:", config_card), 1, 0)
        self.url_preview_label = QLabel("Enter a competition base URL above.", config_card)
        self.url_preview_label.setObjectName("MonoPreview")
        self.url_preview_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        grid.addWidget(self.url_preview_label, 1, 1, 1, 2)

        # Row 2: Folder Name
        grid.addWidget(QLabel("Folder Name:", config_card), 2, 0)
        self.folder_input = QLineEdit(config_card)
        self.folder_input.setPlaceholderText("example-ctf-2026")
        grid.addWidget(self.folder_input, 2, 1, 1, 2)

        # Row 3: Stored Path + native portal Browse button
        grid.addWidget(QLabel("Stored Path:", config_card), 3, 0)
        self.path_input = QLineEdit(config_card)
        self.path_input.setText(str(Path.home()))
        grid.addWidget(self.path_input, 3, 1)
        self.browse_button = QPushButton("Browse…", config_card)
        self.browse_button.setMinimumWidth(110)
        self.browse_button.clicked.connect(self._on_browse_clicked)
        grid.addWidget(self.browse_button, 3, 2)

        # Row 4: API Key (masked) + show toggle + opt-in keyring
        grid.addWidget(QLabel("CTFd API Key:", config_card), 4, 0)
        key_row = QHBoxLayout()
        key_row.setSpacing(8)
        self.api_key_input = QLineEdit(config_card)
        self.api_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.api_key_input.setPlaceholderText("Token kept in memory only unless OS Keyring is checked")
        key_row.addWidget(self.api_key_input, 1)

        self.toggle_key_button = QPushButton("Show", config_card)
        self.toggle_key_button.setCheckable(True)
        self.toggle_key_button.setMinimumWidth(74)
        self.toggle_key_button.toggled.connect(self._on_toggle_key_visibility)
        key_row.addWidget(self.toggle_key_button)

        self.save_keyring_checkbox = QCheckBox("Save in OS Keyring", config_card)
        self.save_keyring_checkbox.setChecked(False)
        if self._keyring.portable_mode:
            self.save_keyring_checkbox.setEnabled(False)
            self.save_keyring_checkbox.setToolTip(
                "Disabled in Portable mode (zero OS keyring or Registry writes)."
            )
        key_row.addWidget(self.save_keyring_checkbox)

        self.clear_keyring_button = QPushButton("Clear Saved", config_card)
        self.clear_keyring_button.clicked.connect(self._on_clear_keyring)
        key_row.addWidget(self.clear_keyring_button)
        grid.addLayout(key_row, 4, 1, 1, 2)

        # Row 5: Sync Behavior
        grid.addWidget(QLabel("Sync Mode:", config_card), 5, 0)
        sync_row = QHBoxLayout()
        sync_row.setSpacing(18)
        self.incremental_radio = QRadioButton(
            "Safe Incremental Sync (update README.md, skip existing archives)", config_card
        )
        self.overwrite_radio = QRadioButton("Clean Overwrite (re-download all files fresh)", config_card)
        self.incremental_radio.setChecked(True)
        self._sync_group = QButtonGroup(config_card)
        self._sync_group.addButton(self.incremental_radio)
        self._sync_group.addButton(self.overwrite_radio)
        sync_row.addWidget(self.incremental_radio)
        sync_row.addWidget(self.overwrite_radio)
        sync_row.addStretch(1)
        grid.addLayout(sync_row, 5, 1, 1, 2)

        config_outer.addLayout(grid)
        body_layout.addWidget(config_card)

        # 4. Controls & Progress card
        progress_card = QFrame(body)
        progress_card.setObjectName("Card")
        progress_layout = QVBoxLayout(progress_card)
        progress_layout.setContentsMargins(16, 12, 16, 12)
        progress_layout.setSpacing(8)

        ctrl_row = QHBoxLayout()
        ctrl_row.setSpacing(10)
        self.start_button = QPushButton("Start Crawl", progress_card)
        self.start_button.setObjectName("PrimaryButton")
        self.start_button.setMinimumWidth(130)
        self.start_button.clicked.connect(self.start_crawl)
        ctrl_row.addWidget(self.start_button)

        self.cancel_button = QPushButton("Cancel", progress_card)
        self.cancel_button.setMinimumWidth(100)
        self.cancel_button.setEnabled(False)
        self.cancel_button.clicked.connect(self.cancel_crawl)
        ctrl_row.addWidget(self.cancel_button)

        self.status_label = QLabel("Idle — Ready to crawl.", progress_card)
        self.status_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        ctrl_row.addWidget(self.status_label, 1)
        progress_layout.addLayout(ctrl_row)

        self.progress_bar = QProgressBar(progress_card)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        progress_layout.addWidget(self.progress_bar)
        body_layout.addWidget(progress_card)

        # 5. Telemetry splitter (left: Challenge Progress table; right: Activity & Warnings log)
        self.splitter = QSplitter(Qt.Orientation.Horizontal, body)
        self.splitter.setChildrenCollapsible(False)

        table_card = QFrame(self.splitter)
        table_card.setObjectName("Card")
        table_layout = QVBoxLayout(table_card)
        table_layout.setContentsMargins(12, 10, 12, 12)
        table_layout.setSpacing(8)
        table_title = QLabel("Archived Challenges", table_card)
        table_title.setObjectName("SectionTitle")
        table_layout.addWidget(table_title)

        self.challenge_table = QTableWidget(0, 4, table_card)
        self.challenge_table.setHorizontalHeaderLabels(["Category", "Challenge", "Status", "Files"])
        self.challenge_table.setAlternatingRowColors(True)
        self.challenge_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.challenge_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.challenge_table.verticalHeader().setVisible(False)
        self.challenge_table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.challenge_table.setWordWrap(False)

        header_view = self.challenge_table.horizontalHeader()
        header_view.setStretchLastSection(False)
        header_view.setMinimumSectionSize(75)
        header_view.setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        header_view.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header_view.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        header_view.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        self.challenge_table.setColumnWidth(0, 130)
        self.challenge_table.setColumnWidth(2, 145)
        self.challenge_table.setColumnWidth(3, 75)
        table_layout.addWidget(self.challenge_table, 1)

        log_card = QFrame(self.splitter)
        log_card.setObjectName("Card")
        log_layout = QVBoxLayout(log_card)
        log_layout.setContentsMargins(12, 10, 12, 12)
        log_layout.setSpacing(8)
        log_title = QLabel("Activity & Warnings Log", log_card)
        log_title.setObjectName("SectionTitle")
        log_layout.addWidget(log_title)

        self.log_view = QPlainTextEdit(log_card)
        self.log_view.setObjectName("ActivityLog")
        self.log_view.setReadOnly(True)
        self.log_view.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        self.log_view.setPlaceholderText("Crawl events, rate-limit retries, and locked-challenge notices appear here.")
        log_layout.addWidget(self.log_view, 1)

        self.splitter.addWidget(table_card)
        self.splitter.addWidget(log_card)
        self.splitter.setSizes([720, 520])
        body_layout.addWidget(self.splitter, 1)

    def _bind_shortcuts(self) -> None:
        QShortcut(QKeySequence("Ctrl+Q"), self, activated=self.close)
        QShortcut(QKeySequence("Escape"), self, activated=self._on_escape)

    def _on_escape(self) -> None:
        if self._cancel_event is not None and not self._cancel_event.is_set():
            self.cancel_crawl()
        elif self.banner.isVisible():
            self.banner.clear_banner()

    def _apply_preferences(self, prefs: AppPreferences) -> None:
        self._prefs = prefs
        idx = self.theme_combo.findData(prefs.theme)
        if idx >= 0:
            self.theme_combo.blockSignals(True)
            self.theme_combo.setCurrentIndex(idx)
            self.theme_combo.blockSignals(False)
        self.apply_theme(prefs.theme)
        if prefs.default_archive_dir:
            archive_path = Path(prefs.default_archive_dir)
            if archive_path.is_dir():
                self.path_input.setText(str(archive_path))

    def open_setup_wizard(self) -> bool:
        """Open the in-app setup wizard and save chosen preferences when accepted."""
        paths = self._runtime_paths
        if paths is None:
            from ..paths import resolve_runtime_paths

            paths = resolve_runtime_paths()
        dialog = FirstRunDialog(paths, self._prefs, self)
        if dialog.exec() == FirstRunDialog.DialogCode.Accepted and dialog.result_preferences is not None:
            try:
                save_preferences(paths, dialog.result_preferences)
            except (OSError, RuntimeError) as exc:
                self.banner.show_message("crit", str(exc))
                return False
            self._apply_preferences(dialog.result_preferences)
            self.banner.show_message("ok", f"Saved setup preferences to {paths.config_file}")
            return True
        return False

    def maybe_run_first_run(self, *, no_first_run: bool = False) -> None:
        """Launch the skippable First-Run Setup Wizard once unless suppressed or pre-seeded."""
        if no_first_run or self._runtime_paths is None or self._prefs.first_run_completed:
            return
        self.open_setup_wizard()

    def apply_theme(self, preference: str) -> str:
        """Apply 'system' | 'parchment' | 'mahogany' theme from design/tokens.json."""
        self._theme_preference = preference
        effective = resolve_effective_theme(preference)
        tokens = load_theme_tokens(effective)
        app = QApplication.instance()
        if isinstance(app, QApplication):
            app.setPalette(build_qpalette(tokens))
        self.setStyleSheet(build_stylesheet(tokens))
        return effective

    def _on_theme_changed(self, index: int) -> None:
        pref = str(self.theme_combo.itemData(index) or "system")
        self.apply_theme(pref)

    def _on_url_changed(self, text: str) -> None:
        trimmed = text.strip()
        if not trimmed:
            self.url_preview_label.setText("Enter a competition base URL above.")
            return
        try:
            normalized = normalize_base_url(trimmed)
        except ValueError as exc:
            self.url_preview_label.setText(f"Invalid URL: {exc}")
            return
        self.url_preview_label.setText(f"{normalized}/api/v1")

        # If user has no key typed yet, opportunistically prefill from OS keyring if saved.
        if not self.api_key_input.text().strip():
            saved = self._keyring.load_key(normalized)
            if saved:
                self.api_key_input.setText(saved)
                self.save_keyring_checkbox.setChecked(True)

    def _on_browse_clicked(self) -> None:
        start_dir = self.path_input.text().strip() or str(Path.home())
        # Qt6 automatically routes QFileDialog to xdg-desktop-portal on Wayland/KDE/GNOME.
        chosen = QFileDialog.getExistingDirectory(
            self,
            "Select Output Parent Directory",
            start_dir,
            QFileDialog.Option.ShowDirsOnly,
        )
        if chosen:
            self.path_input.setText(chosen)

    def _on_toggle_key_visibility(self, checked: bool) -> None:
        self.api_key_input.setEchoMode(
            QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password
        )
        self.toggle_key_button.setText("Hide" if checked else "Show")

    def _on_clear_keyring(self) -> None:
        try:
            normalized = normalize_base_url(self.url_input.text())
        except ValueError:
            self.banner.show_message("warn", "Enter a valid CTFd Base URL before clearing its keyring entry.")
            return
        ok, msg = self._keyring.clear_key(normalized)
        self.banner.show_message("info" if ok else "warn", msg)

    def current_sync_mode(self) -> SyncMode:
        return SyncMode.OVERWRITE if self.overwrite_radio.isChecked() else SyncMode.INCREMENTAL

    def append_log(self, message: str) -> None:
        safe = format_ui_inline_text(redact_secret(message, self._active_secret))
        self.log_view.appendPlainText(safe)

    def _set_running_state(self, running: bool) -> None:
        self.start_button.setEnabled(not running)
        self.cancel_button.setEnabled(running)
        self.url_input.setEnabled(not running)
        self.folder_input.setEnabled(not running)
        self.path_input.setEnabled(not running)
        self.browse_button.setEnabled(not running)
        self.api_key_input.setEnabled(not running)
        self.incremental_radio.setEnabled(not running)
        self.overwrite_radio.setEnabled(not running)

    def start_crawl(self) -> bool:
        """Validate inputs and start a background CTFd crawl worker."""
        if self._thread is not None and self._thread.isRunning():
            return False

        self.banner.clear_banner()
        try:
            normalized_url = normalize_base_url(self.url_input.text())
        except ValueError as exc:
            self.banner.show_message("crit", str(exc))
            return False

        folder_name = self.folder_input.text().strip()
        if not folder_name:
            self.banner.show_message("crit", "Folder Name is required.")
            return False

        stored_text = self.path_input.text().strip()
        stored_path = Path(stored_text).expanduser()
        if not stored_text or not stored_path.is_dir():
            self.banner.show_message("crit", "Stored Path must point to an existing directory.")
            return False

        credential_text = self.api_key_input.text().strip()
        if not credential_text:
            self.banner.show_message("crit", "CTFd API Key is required.")
            return False

        self._active_secret = credential_text
        if self.save_keyring_checkbox.isChecked():
            ok, msg = self._keyring.save_key(normalized_url, credential_text)
            if not ok:
                self.append_log(msg)

        config = CrawlConfig(
            base_url=normalized_url,
            folder_name=folder_name,
            stored_path=stored_path,
            credential=credential_text,
            sync_mode=self.current_sync_mode(),
        )

        self.challenge_table.setRowCount(0)
        self.log_view.clear()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.status_label.setText("Starting crawl…")
        self._set_running_state(True)

        self._cancel_event = threading.Event()
        self._thread = QThread(self)
        self._worker = CrawlWorker(
            config,
            self._cancel_event,
            base_backoff_seconds=self._base_backoff,
        )
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.progress_updated.connect(self._on_progress_updated)
        self._worker.challenge_updated.connect(self._on_challenge_updated)
        self._worker.log_emitted.connect(self.append_log)
        self._worker.crawl_finished.connect(self._on_crawl_finished)
        self._worker.crawl_failed.connect(self._on_crawl_failed)
        self._thread.start()
        return True

    def cancel_crawl(self) -> None:
        if self._cancel_event is not None and not self._cancel_event.is_set():
            self._cancel_event.set()
            self.cancel_button.setEnabled(False)
            self.status_label.setText("Cancelling active crawl…")
            self.append_log("Cancellation requested; waiting for active request to finish.")

    def _cleanup_worker(self) -> None:
        if self._thread is not None:
            self._thread.quit()
            self._thread.wait(5000)
            self._thread.deleteLater()
            self._thread = None
        if self._worker is not None:
            self._worker.deleteLater()
            self._worker = None
        self._set_running_state(False)

    def _on_progress_updated(self, done: int, total: int, status: str) -> None:
        self.status_label.setText(format_ui_inline_text(redact_secret(status, self._active_secret)))
        if total <= 0:
            self.progress_bar.setRange(0, 0)
        else:
            self.progress_bar.setRange(0, total)
            self.progress_bar.setValue(min(done, total))

    def _on_challenge_updated(self, category: str, challenge: str, state: str, file_count: int) -> None:
        row = self.challenge_table.rowCount()
        self.challenge_table.insertRow(row)

        cat_item = QTableWidgetItem(category)
        cat_item.setToolTip(category)

        chal_item = QTableWidgetItem(challenge)
        chal_item.setToolTip(challenge)

        badge = _STATUS_BADGE_MAP.get(state, state)
        state_item = QTableWidgetItem(badge)
        state_item.setToolTip(state)

        files_item = QTableWidgetItem(str(file_count))
        files_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        self.challenge_table.setItem(row, 0, cat_item)
        self.challenge_table.setItem(row, 1, chal_item)
        self.challenge_table.setItem(row, 2, state_item)
        self.challenge_table.setItem(row, 3, files_item)

    def _on_crawl_finished(self, summary: CrawlSummary) -> None:
        self._cleanup_worker()
        if summary.cancelled:
            self.banner.show_message(
                "warn",
                f"Crawl cancelled. Archived {summary.challenges_archived} challenge(s) to {summary.output_root}.",
            )
        elif summary.warnings:
            self.banner.show_message(
                "warn",
                f"Archived {summary.challenges_archived} challenge(s) with {len(summary.warnings)} warning(s). Output: {summary.output_root}",
            )
        else:
            self.banner.show_message(
                "ok",
                f"Archived {summary.challenges_archived} challenge(s) across {summary.categories_count} categories into {summary.output_root}.",
            )

    def _on_crawl_failed(self, error_text: str) -> None:
        self._cleanup_worker()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.status_label.setText("Crawl stopped due to an error.")
        safe_err = redact_secret(error_text, self._active_secret)
        self.append_log(f"ERROR: {safe_err}")
        self.banner.show_message("crit", safe_err)

    def closeEvent(self, event: object) -> None:  # noqa: N802
        if self._cancel_event is not None:
            self._cancel_event.set()
        if self._thread is not None and self._thread.isRunning():
            self._thread.quit()
            self._thread.wait(3000)
        super().closeEvent(event)  # type: ignore[arg-type]
