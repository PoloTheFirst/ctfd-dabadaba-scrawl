"""Main PySide6 desktop window for CTFd Dabadaba Scrawl (1280x800 layout invariant)."""

from __future__ import annotations

import json
import re
import threading
from pathlib import Path

from PySide6.QtCore import QFileDevice, QIODevice, QSaveFile, Qt, QThread, QTimer
from PySide6.QtGui import (
    QCloseEvent,
    QIcon,
    QKeySequence,
    QPainter,
    QPaintEvent,
    QPen,
    QResizeEvent,
    QShortcut,
)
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
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QSizePolicy,
    QSplitter,
    QStyle,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .. import APP_NAME, __version__, __version_code__
from ..ctfd_client import normalize_base_url, redact_secret
from ..models import CrawlConfig, CrawlSummary, SyncMode
from ..output_plan import preview_output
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


class ThemePicker(QComboBox):
    """Keep the dropdown indicator visible on both native and styled Qt themes."""

    def paintEvent(self, event: QPaintEvent) -> None:
        super().paintEvent(event)
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            pen = QPen(self.palette().text().color(), 2)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            x = 15 if self.isRightToLeft() else self.width() - 15
            y = self.height() // 2
            painter.drawLine(x - 4, y - 2, x, y + 2)
            painter.drawLine(x, y + 2, x + 4, y - 2)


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
        self._message.setTextFormat(Qt.TextFormat.PlainText)
        self._message.setWordWrap(True)
        self._message.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

        self._dismiss = QPushButton("Dismiss", self)
        self._dismiss.setAccessibleName("Dismiss notice")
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
        unique_lines = list(dict.fromkeys(line.strip() for line in message.splitlines() if line.strip()))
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
        self._key_origin = ""
        portable = runtime_paths.portable if runtime_paths is not None else False
        self._keyring = keyring_store or KeyringStore(portable_mode=portable)
        self._base_backoff = base_backoff_seconds
        self._cancel_event: threading.Event | None = None
        self._thread: QThread | None = None
        self._close_pending = False
        self._worker: CrawlWorker | None = None
        self._active_secret: str = ""
        self._prefs = load_preferences(runtime_paths) if runtime_paths is not None else AppPreferences()
        self._theme_preference: str = self._prefs.theme
        self._metrics = load_theme_tokens(resolve_effective_theme(self._theme_preference))

        self.setWindowTitle(APP_NAME)
        self.resize(1280, 800)
        self.setMinimumSize(960, 640)

        emblem_path = locate_repo_asset("branding/source/ctfd-dabadaba-scrawl-logo.png")
        if emblem_path is not None:
            self.setWindowIcon(QIcon(str(emblem_path)))

        self._build_ui(emblem_path)
        self._bind_shortcuts()
        self._apply_preferences(self._prefs)
        self._draft_timer = QTimer(self, singleShot=True, interval=450)
        self._draft_timer.timeout.connect(self._save_draft)
        if self._runtime_paths is not None:
            self._restore_draft()
            for field in (self.url_input, self.folder_input, self.path_input):
                field.textChanged.connect(self._schedule_draft)
        QApplication.styleHints().colorSchemeChanged.connect(self._on_system_theme)

    def _on_system_theme(self) -> None:
        if self._theme_preference == "system":
            self.apply_theme("system")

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
        header_layout.setContentsMargins(24, 14, 24, 10)
        header_layout.setSpacing(12)

        if emblem_path is not None:
            icon_lbl = QLabel(header)
            icon_lbl.setPixmap(QIcon(str(emblem_path)).pixmap(40, 40))
            header_layout.addWidget(icon_lbl)

        title_lbl = QLabel(APP_NAME, header)
        title_lbl.setObjectName("AppTitle")
        header_layout.addWidget(title_lbl)

        self.version_pill = QLabel(f"v{__version__} ({__version_code__})", header)
        self.version_pill.setObjectName("VersionPill")
        header_layout.addWidget(self.version_pill)

        header_layout.addStretch(1)

        theme_lbl = QLabel("Theme:", header)
        theme_lbl.setObjectName("MutedText")
        header_layout.addWidget(theme_lbl)

        self.theme_combo = ThemePicker(header)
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

        panes = QHBoxLayout()
        panes.setSpacing(16)
        body_layout.addLayout(panes, 1)
        form = QScrollArea(body)
        form.setObjectName("FormScroll")
        form.setWidgetResizable(True)
        form.setFrameShape(QFrame.Shape.NoFrame)
        form.setMinimumWidth(394)
        form.setMaximumWidth(496)
        panes.addWidget(form, 4)
        results = QVBoxLayout()
        results.setSpacing(14)
        panes.addLayout(results, 7)

        # The form scrolls independently on small displays and at large font sizes.
        config_card = QFrame(body)
        config_card.setObjectName("Card")
        config_outer = QVBoxLayout(config_card)
        config_outer.setContentsMargins(16, 12, 16, 14)
        config_outer.setSpacing(10)

        cfg_heading = QLabel("Export setup", config_card)
        cfg_heading.setObjectName("SectionTitle")
        heading = QHBoxLayout()
        heading.addWidget(cfg_heading, 1)
        self.forget_button = QPushButton("Forget inputs", config_card)
        self.forget_button.setObjectName("TextButton")
        self.forget_button.setToolTip(
            "Clear the last export form on this device. Saved keys stay in the keyring."
        )
        self.forget_button.clicked.connect(self._forget_draft)
        heading.addWidget(self.forget_button)
        config_outer.addLayout(heading)

        self.form_hint = QLabel("The URL and destination stay on this device.", config_card)
        self.form_hint.setObjectName("MutedText")
        self.form_hint.setWordWrap(True)
        config_outer.addWidget(self.form_hint)

        def field_label(text: str) -> QLabel:
            label = QLabel(text, config_card)
            label.setObjectName("FieldLabel")
            return label

        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(8)
        grid.setColumnStretch(0, 1)

        # Row 0: Base URL
        grid.addWidget(field_label("Competition URL"), 0, 0, 1, 2)
        self.url_input = QLineEdit(config_card)
        self.url_input.setPlaceholderText("https://ctf.example.org")
        self.url_input.textChanged.connect(self._on_url_changed)
        grid.addWidget(self.url_input, 1, 0, 1, 2)

        # Row 1: Normalized API preview
        self.url_preview_label = QLabel("Enter a competition base URL above.", config_card)
        self.url_preview_label.setObjectName("MonoPreview")
        self.url_preview_label.setTextFormat(Qt.TextFormat.PlainText)
        self.url_preview_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.url_preview_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        grid.addWidget(self.url_preview_label, 2, 0, 1, 2)

        # Row 2: Folder Name
        grid.addWidget(field_label("Folder name"), 3, 0, 1, 2)
        self.folder_input = QLineEdit(config_card)
        self.folder_input.setPlaceholderText("example-ctf-2026")
        grid.addWidget(self.folder_input, 4, 0, 1, 2)

        # Row 3: Stored Path + native portal Browse button
        grid.addWidget(field_label("Save to"), 5, 0, 1, 2)
        self.path_input = QLineEdit(config_card)
        self.path_input.setText(str(Path.home()))
        grid.addWidget(self.path_input, 6, 0)
        self.browse_button = QPushButton("Browse…", config_card)
        self.browse_button.setMinimumWidth(110)
        self.browse_button.clicked.connect(self._on_browse_clicked)
        grid.addWidget(self.browse_button, 6, 1)

        # Row 4: API Key (masked) + show toggle + opt-in keyring
        grid.addWidget(field_label("API key"), 7, 0, 1, 2)
        key_row = QHBoxLayout()
        key_row.setSpacing(8)
        self.api_key_input = QLineEdit(config_card)
        self.api_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.api_key_input.setPlaceholderText("Kept in memory by default")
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
        grid.addLayout(key_row, 8, 0, 1, 2)
        key_options = QHBoxLayout()
        key_options.addWidget(self.save_keyring_checkbox)
        key_options.addStretch()

        self.clear_keyring_button = QPushButton("Clear Saved", config_card)
        self.clear_keyring_button.setObjectName("TextButton")
        self.clear_keyring_button.clicked.connect(self._on_clear_keyring)
        key_options.addWidget(self.clear_keyring_button)
        grid.addLayout(key_options, 9, 0, 1, 2)

        # Row 5: Sync Behavior
        grid.addWidget(field_label("Existing files"), 10, 0, 1, 2)
        sync_row = QHBoxLayout()
        sync_row.setSpacing(3)
        self.incremental_radio = QRadioButton("Incremental sync", config_card)
        self.overwrite_radio = QRadioButton("Clean overwrite", config_card)
        self.incremental_radio.setToolTip("Refresh README files and keep existing archives")
        self.overwrite_radio.setToolTip("Replace the whole folder after a new export completes")
        self.incremental_radio.setChecked(True)
        self._sync_group = QButtonGroup(config_card)
        self._sync_group.addButton(self.incremental_radio)
        self._sync_group.addButton(self.overwrite_radio)
        self.incremental_radio.setObjectName("ModeStart")
        self.overwrite_radio.setObjectName("ModeEnd")
        sync_row.addWidget(self.incremental_radio)
        sync_row.addWidget(self.overwrite_radio)
        self.destination_hint = QLabel(config_card)
        self.destination_hint.setObjectName("MonoPreview")
        self.destination_hint.setTextFormat(Qt.TextFormat.PlainText)
        self.destination_hint.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        grid.addWidget(self.destination_hint, 12, 0, 1, 2)
        for field, name in (
            (self.url_input, "CTFd base URL"),
            (self.folder_input, "Folder name"),
            (self.path_input, "Output parent directory"),
            (self.api_key_input, "CTFd API key"),
        ):
            field.setAccessibleName(name)
        self.theme_combo.setAccessibleName("Theme")
        self.folder_input.textChanged.connect(self._update_destination)
        self.path_input.textChanged.connect(self._update_destination)
        self.overwrite_radio.toggled.connect(self._update_destination)
        self._update_destination()
        grid.addLayout(sync_row, 11, 0, 1, 2)

        config_outer.addLayout(grid)
        config_outer.addStretch()
        form.setWidget(config_card)

        # 4. Controls & Progress card
        progress_card = QFrame(body)
        progress_card.setObjectName("Progress")
        progress_layout = QVBoxLayout(progress_card)
        progress_layout.setContentsMargins(16, 12, 16, 12)
        progress_layout.setSpacing(8)

        ctrl_row = QHBoxLayout()
        ctrl_row.setSpacing(10)
        self.start_button = QPushButton("Start Crawl", progress_card)
        self.start_button.setObjectName("PrimaryButton")
        self.start_button.setProperty("launch", True)
        self.start_button.setMinimumWidth(142)
        self.start_button.clicked.connect(self.start_crawl)

        self.cancel_button = QPushButton("Cancel", progress_card)
        self.cancel_button.setMinimumWidth(100)
        self.cancel_button.setEnabled(False)
        self.cancel_button.clicked.connect(self.cancel_crawl)

        self.status_label = QLabel("Ready to export", progress_card)
        self.status_label.setTextFormat(Qt.TextFormat.PlainText)
        self.status_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.status_label.setObjectName("ProgressTitle")
        overview = QVBoxLayout()
        overview.setSpacing(3)
        self.export_heading = QLabel("Export progress", progress_card)
        self.export_heading.setObjectName("ProgressHeading")
        self.export_heading.setTextFormat(Qt.TextFormat.PlainText)
        overview.addWidget(self.export_heading)
        overview.addWidget(self.status_label)
        ctrl_row.addLayout(overview, 1)
        ctrl_row.addWidget(self.cancel_button)
        ctrl_row.addWidget(self.start_button)
        progress_layout.addLayout(ctrl_row)

        self.progress_bar = QProgressBar(progress_card)
        self.progress_bar.setAccessibleName("Export progress")
        self.progress_bar.setTextVisible(False)
        self.progress_bar.resetFormat()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        progress_layout.addWidget(self.progress_bar)
        results.addWidget(progress_card)

        # Keep results and the activity log visible alongside the export form.
        self.splitter = QSplitter(Qt.Orientation.Vertical, body)
        self.splitter.setChildrenCollapsible(False)

        table_card = QFrame(self.splitter)
        table_card.setObjectName("Card")
        table_layout = QVBoxLayout(table_card)
        table_layout.setContentsMargins(12, 10, 12, 12)
        table_layout.setSpacing(8)
        table_title = QLabel("Challenges", table_card)
        table_title.setObjectName("SectionTitle")
        table_head = QHBoxLayout()
        table_head.addWidget(table_title)
        self.result_count = QLabel("0", table_card)
        self.result_count.setObjectName("CountBadge")
        table_head.addWidget(self.result_count)
        table_head.addStretch()
        table_layout.addLayout(table_head)

        self.challenge_table = QTableWidget(0, 4, table_card)
        self.challenge_table.setHorizontalHeaderLabels(["Category", "Challenge", "Status", "Files"])
        self.challenge_table.setShowGrid(False)
        self.challenge_table.verticalHeader().setDefaultSectionSize(40)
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
        self.challenge_table.setColumnWidth(0, 124)
        self.challenge_table.setColumnWidth(2, 126)
        self.challenge_table.setColumnWidth(3, 75)
        self.challenge_table.setAccessibleName("Challenge results")
        self.empty_results = QLabel(
            "Export a competition to see its challenges here.", self.challenge_table.viewport()
        )
        self.empty_results.setWordWrap(True)
        self.empty_results.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_results.setObjectName("MutedText")
        placeholder = QVBoxLayout(self.challenge_table.viewport())
        placeholder.addWidget(self.empty_results)
        table_layout.addWidget(self.challenge_table, 1)

        log_card = QFrame(self.splitter)
        log_card.setObjectName("Card")
        log_layout = QVBoxLayout(log_card)
        log_layout.setContentsMargins(12, 10, 12, 12)
        log_layout.setSpacing(8)
        log_title = QLabel("Activity", log_card)
        log_title.setObjectName("SectionTitle")
        log_layout.addWidget(log_title)

        self.log_view = QPlainTextEdit(log_card)
        self.log_view.setObjectName("ActivityLog")
        self.log_view.setReadOnly(True)
        self.log_view.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        self.log_view.setPlaceholderText(
            "Crawl events, rate-limit retries, and locked-challenge notices appear here."
        )
        log_layout.addWidget(self.log_view, 1)

        self.splitter.addWidget(table_card)
        self.splitter.addWidget(log_card)
        self.splitter.setSizes([380, 170])
        results.addWidget(self.splitter, 1)
        self._body_layout = body_layout
        self._config_layout = config_outer
        self._progress_layout = progress_layout

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        # Preserve the gap between adjacent fields even with a visible banner.
        compact = event.size().height() < 720
        gap = int(self._metrics["compactGap" if compact else "gap"][:-2])
        gutter = int(self._metrics["gutter"][:-2])
        self._body_layout.setSpacing(gap)
        self._body_layout.setContentsMargins(gutter, gap, gutter, gap)
        self._config_layout.setContentsMargins(gutter + 4, gap + 6, gutter + 4, gap + 6)
        self._config_layout.setSpacing(int(self._metrics["compactGap"][:-2]))
        self._progress_layout.setContentsMargins(gutter + 6, gap + 6, gutter + 6, gap + 6)

    def _update_destination(self) -> None:
        folder = self.folder_input.text().strip()
        parent = self.path_input.text().strip()
        if not folder or not parent:
            hint = "Choose a parent directory and a folder name."
        else:
            plan = preview_output(Path(parent), folder)
            if plan["code"] == "invalid_destination":
                hint = "Choose a valid output folder."
            elif plan["ok"]:
                hint = f"Create {plan['index']}"
            elif self.overwrite_radio.isChecked():
                hint = f"Replace entire folder · {plan['folder']}"
            else:
                hint = f"Keep archives · Update {plan['index']}"
        self.destination_hint.setToolTip(hint)
        self.destination_hint.setAccessibleName(hint)
        self.destination_hint.setText(hint)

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
            if self._runtime_paths is not None:
                self._schedule_draft()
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
        self._metrics = tokens
        app = QApplication.instance()
        if isinstance(app, QApplication):
            app.setPalette(build_qpalette(tokens))
        self.setStyleSheet(build_stylesheet(tokens))
        return effective

    def _on_theme_changed(self, index: int) -> None:
        pref = str(self.theme_combo.itemData(index) or "system")
        self.apply_theme(pref)

    @staticmethod
    def _safe_url(raw: str) -> str:
        try:
            return normalize_base_url(raw)
        except ValueError:
            return ""

    def _draft_file(self) -> Path:
        if self._runtime_paths is None:
            raise OSError("No settings folder")
        return self._runtime_paths.config_dir / "last-export.json"

    def _restore_draft(self) -> None:
        try:
            data = json.loads(self._draft_file().read_text(encoding="utf-8"))
            if not isinstance(data, dict) or data.get("schema") != 1:
                return
            url, folder, parent = (data.get(key) for key in ("url", "folder", "parent"))
            if not isinstance(url, str) or not isinstance(folder, str) or not isinstance(parent, str):
                return
            if any("\x00" in value for value in (url, folder, parent)):
                return
            self.url_input.setText(self._safe_url(url))
            if url or folder:
                self.form_hint.setText("Restored the last form. Check the destination before starting.")
            self.folder_input.setText(folder)
            if parent:
                self.path_input.setText(parent)
            if parent and not Path(parent).is_dir():
                self.banner.show_message(
                    "warn", "The last destination is unavailable. Choose another folder."
                )
        except (OSError, ValueError):
            return

    def _schedule_draft(self) -> None:
        self._draft_timer.start()

    def _save_draft(self) -> None:
        # Deliberately exclude passwords, keyring options and overwrite mode.
        fields = {
            "url": self._safe_url(self.url_input.text()),
            "folder": self.folder_input.text().strip(),
            "parent": self.path_input.text().strip(),
        }
        excluded_value = self.api_key_input.text().strip()
        for name, value in fields.items():
            if (excluded_value and excluded_value in value) or "ctfd_" in value.lower():
                fields[name] = ""
        try:
            path = self._draft_file()
            path.parent.mkdir(parents=True, exist_ok=True)
            output = QSaveFile(str(path))
            data = json.dumps({"schema": 1, **fields}, ensure_ascii=False).encode("utf-8")
            if not output.open(QIODevice.OpenModeFlag.WriteOnly):
                raise OSError
            if not output.setPermissions(
                QFileDevice.Permission.ReadOwner | QFileDevice.Permission.WriteOwner
            ):
                output.cancelWriting()
                raise OSError
            if output.write(data) != len(data) or not output.commit():
                raise OSError
        except OSError:
            self.banner.show_message("warn", "Could not remember this form. Check the settings folder.")

    def _forget_draft(self) -> None:
        self.form_hint.setText("The URL and destination stay on this device.")
        self.url_input.clear()
        self.folder_input.clear()
        self.api_key_input.clear()
        self.save_keyring_checkbox.setChecked(False)
        self.toggle_key_button.setChecked(False)
        self.incremental_radio.setChecked(True)
        self.path_input.setText(self._prefs.default_archive_dir or str(Path.home()))
        self._draft_timer.stop()
        if self._runtime_paths is not None:
            try:
                self._draft_file().unlink(missing_ok=True)
            except OSError:
                self.banner.show_message(
                    "warn", "Could not remove the saved form. Check the settings folder."
                )
                return
        self.banner.show_message("ok", "Cleared the form. Saved keyring entries are unchanged.")

    def _on_url_changed(self, text: str) -> None:
        if self._key_origin and self._key_origin != self._safe_url(text):
            self.api_key_input.clear()
            self.save_keyring_checkbox.setChecked(False)
            self._key_origin = ""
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
                self._key_origin = normalized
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
        self.api_key_input.setEchoMode(QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password)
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
        self.setup_button.setEnabled(not running)
        self.forget_button.setEnabled(not running)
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

        plan = preview_output(stored_path, folder_name)
        if plan["code"] == "invalid_destination":
            self.banner.show_message("crit", str(plan["next"]))
            return False
        if self.overwrite_radio.isChecked() and plan["code"] == "destination_exists":
            question = QMessageBox(self)
            question.setWindowTitle("Confirm clean overwrite")
            question.setTextFormat(Qt.TextFormat.PlainText)
            question.setText(f"Replace the entire folder {plan['folder']}?")
            question.setInformativeText(
                "All existing files in this folder will be replaced, including unrelated files. "
                "Choose incremental sync to keep existing archives."
            )
            question.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel)
            question.setDefaultButton(QMessageBox.StandardButton.Cancel)
            if question.exec() != QMessageBox.StandardButton.Yes:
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

        self.result_count.setText("0")
        self.empty_results.show()
        self.challenge_table.setRowCount(0)
        self.log_view.clear()
        self.progress_bar.resetFormat()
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
        self._worker.crawl_cancelled.connect(self._on_cancelled)
        self._thread.finished.connect(self._worker.deleteLater)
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
        self._worker = None
        self._cancel_event = None
        self._active_secret = ""
        self._set_running_state(False)
        self._update_destination()
        if self._close_pending:
            QTimer.singleShot(0, self.close)

    def _on_progress_updated(self, done: int, total: int, status: str) -> None:
        if self._cancel_event is not None and self._cancel_event.is_set():
            return
        self.status_label.setText(format_ui_inline_text(redact_secret(status, self._active_secret)))
        if total <= 0:
            if self.style().styleHint(QStyle.StyleHint.SH_Widget_Animate, None, self):
                self.progress_bar.setRange(0, 0)
            else:
                self.progress_bar.setRange(0, 100)
                self.progress_bar.setValue(0)
                self.progress_bar.setFormat("…")
        else:
            self.progress_bar.resetFormat()
            self.progress_bar.setRange(0, total)
            self.progress_bar.setValue(min(done, total))

    def _on_challenge_updated(self, category: str, challenge: str, state: str, file_count: int) -> None:
        row = self.challenge_table.rowCount()
        self.empty_results.hide()
        self.challenge_table.insertRow(row)
        self.result_count.setText(str(row + 1))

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
        if summary.cancelled:
            self._on_cancelled()
            return
        self._cleanup_worker()
        if summary.warnings:
            self.banner.show_message(
                "warn",
                f"Archived {summary.challenges_archived} challenge(s) with {len(summary.warnings)} warning(s). Output: {summary.output_root}",
            )
        else:
            self.banner.show_message(
                "ok",
                f"Archived {summary.challenges_archived} challenge(s) across {summary.categories_count} categories into {summary.output_root}.",
            )

    def _on_cancelled(self) -> None:
        self._cleanup_worker()
        self.progress_bar.resetFormat()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.status_label.setText("Crawl cancelled.")
        if self.overwrite_radio.isChecked():
            self.challenge_table.setRowCount(0)
            message = "Clean overwrite cancelled. The destination was left unchanged."
        else:
            message = "Incremental sync cancelled. Completed files remain in the output folder."
        self.banner.show_message("warn", message)

    def _on_crawl_failed(self, error_text: str) -> None:
        safe_err = redact_secret(error_text, self._active_secret)
        self._cleanup_worker()
        self.progress_bar.resetFormat()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        if self.overwrite_radio.isChecked():
            self.challenge_table.setRowCount(0)
        self.status_label.setText("Crawl stopped due to an error.")
        self.append_log(f"ERROR: {safe_err}")
        self.banner.show_message("crit", safe_err)

    def closeEvent(self, event: QCloseEvent) -> None:
        if self._thread is not None and self._thread.isRunning():
            self._close_pending = True
            self.cancel_crawl()
            event.ignore()
            return
        if self._draft_timer.isActive():
            self._draft_timer.stop()
            self._save_draft()
        super().closeEvent(event)
