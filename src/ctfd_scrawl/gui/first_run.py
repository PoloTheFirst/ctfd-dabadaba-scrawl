"""Skippable in-app First-Run Setup Wizard (Linux native & Windows Portable builds)."""

from __future__ import annotations

import tempfile
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QTextOption
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from .. import APP_NAME, __version__, __version_code__
from ..paths import AppPreferences, RuntimePaths
from .theme import ThemePicker, build_qpalette, build_stylesheet, load_theme_tokens, resolve_effective_theme


class FirstRunDialog(QDialog):
    """Lightweight three-step onboarding wizard running in the user's session."""

    def __init__(
        self,
        runtime_paths: RuntimePaths,
        current_prefs: AppPreferences,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._paths = runtime_paths
        self._prefs = current_prefs
        self._result_prefs: AppPreferences | None = None

        self.setWindowTitle(f"{APP_NAME} — First-Run Setup · v{__version__} ({__version_code__})")
        self.setObjectName("SetupDialog")
        if parent is None:
            tokens = load_theme_tokens(resolve_effective_theme(current_prefs.theme))
            self.setPalette(build_qpalette(tokens))
            self.setStyleSheet(build_stylesheet(tokens))
        self.setMinimumSize(480, 424)
        self.resize(648, 460)

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(12)

        mode_label = "Portable setup" if runtime_paths.portable else "Desktop setup"
        heading = QVBoxLayout()
        heading.setSpacing(4)
        self.header_label = QLabel(f"Set up {APP_NAME}", self)
        self.header_label.setObjectName("AppTitle")
        heading.addWidget(self.header_label)

        self.subtitle_label = QLabel(
            f"{mode_label} · You can change these settings later.",
            self,
        )
        self.subtitle_label.setObjectName("MutedText")
        self.subtitle_label.setWordWrap(True)
        heading.addWidget(self.subtitle_label)
        root.addLayout(heading)

        self.stack = QStackedWidget(self)
        rail = QFrame(self)
        rail.setObjectName("StepRail")
        steps = QHBoxLayout(rail)
        steps.setContentsMargins(4, 4, 4, 4)
        steps.setSpacing(4)
        self.step_labels = []
        for number, text in enumerate(("Destination", "Preferences", "Review"), 1):
            label = QLabel(f"{number}   {text}", rail)
            label.setObjectName("StepLabel")
            self.step_labels.append(label)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            steps.addWidget(label, 1)
        root.addWidget(rail)
        root.addWidget(self.stack, 1)
        self.stack.currentChanged.connect(self._show_step)
        self._show_step(0)

        # Page 0: Archive storage folder
        page0 = QFrame(self.stack)
        page0.setObjectName("Card")
        p0_layout = QVBoxLayout(page0)
        p0_layout.setContentsMargins(20, 16, 20, 16)
        p0_layout.setSpacing(12)
        p0_title = QLabel("Default archive folder", page0)
        p0_title.setObjectName("SectionTitle")
        p0_layout.addWidget(p0_title)
        p0_desc = QLabel(
            "Choose a location for your competition folders.",
            page0,
        )
        p0_desc.setWordWrap(True)
        p0_layout.addWidget(p0_desc)

        dir_row = QHBoxLayout()
        dir_row.setSpacing(8)
        default_dir = current_prefs.default_archive_dir or str(runtime_paths.default_archive_dir)
        self.archive_dir_input = QLineEdit(default_dir, page0)
        self.archive_dir_input.setAccessibleName(p0_title.text())
        p0_title.setBuddy(self.archive_dir_input)
        self.browse_button = QPushButton("Browse…", page0)
        self.browse_button.clicked.connect(self._on_browse)
        dir_row.addWidget(self.archive_dir_input, 1)
        dir_row.addWidget(self.browse_button)
        p0_layout.addLayout(dir_row)
        destination_hint = QLabel("You can choose a different location for each export.", page0)
        destination_hint.setObjectName("MutedText")
        destination_hint.setWordWrap(True)
        p0_layout.addWidget(destination_hint)
        p0_layout.addStretch(1)
        self.stack.addWidget(page0)

        # Page 1: Sanitization & Theme
        page1 = QFrame(self.stack)
        page1.setObjectName("Card")
        p1_layout = QVBoxLayout(page1)
        p1_layout.setContentsMargins(20, 16, 20, 16)
        p1_layout.setSpacing(10)
        p1_title = QLabel("Filenames and theme", page1)
        p1_title.setObjectName("SectionTitle")
        p1_layout.addWidget(p1_title)

        self.reversible_checkbox = QCheckBox(
            "Use reversible filenames",
            page1,
        )
        self.reversible_checkbox.setChecked(current_prefs.reversible_transliteration)
        p1_layout.addWidget(self.reversible_checkbox, 0, Qt.AlignmentFlag.AlignLeft)
        explanation = QLabel(
            "Recommended for sharing archives across Linux, Windows and Discord. "
            "You can recover the original names.",
            page1,
        )
        explanation.setWordWrap(True)
        explanation.setObjectName("MutedText")
        self.reversible_checkbox.setAccessibleDescription(explanation.text())
        p1_layout.addWidget(explanation)

        theme_row = QHBoxLayout()
        theme_row.setSpacing(12)
        theme_label = QLabel("Default theme", page1)
        theme_row.addWidget(theme_label)
        self.theme_combo = ThemePicker(page1)
        self.theme_combo.setAccessibleName(theme_label.text())
        theme_label.setBuddy(self.theme_combo)
        self.theme_combo.addItem("System", "system")
        self.theme_combo.addItem("Parchment (Light)", "parchment")
        self.theme_combo.addItem("Mahogany (Dark)", "mahogany")
        idx = self.theme_combo.findData(current_prefs.theme)
        if idx >= 0:
            self.theme_combo.setCurrentIndex(idx)
        theme_row.addWidget(self.theme_combo, 1)
        p1_layout.addLayout(theme_row)
        p1_layout.addStretch(1)
        self.stack.addWidget(page1)

        # Page 2: Summary
        page2 = QFrame(self.stack)
        page2.setObjectName("Card")
        p2_layout = QVBoxLayout(page2)
        p2_layout.setContentsMargins(20, 16, 20, 16)
        p2_layout.setSpacing(10)
        p2_title = QLabel("Review settings", page2)
        p2_title.setObjectName("SectionTitle")
        p2_layout.addWidget(p2_title)

        # Keep long paths readable and selectable without widening every page.
        self.summary_view = QPlainTextEdit(page2)
        self.summary_view.setAccessibleName(p2_title.text())
        self.summary_view.setObjectName("SetupReview")
        self.summary_view.setReadOnly(True)
        self.summary_view.setTabChangesFocus(True)
        self.summary_view.setWordWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        p2_layout.addWidget(self.summary_view, 1)
        self.stack.addWidget(page2)

        # Footer controls
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        self.skip_button = QPushButton("Skip for now", self)
        self.skip_button.setObjectName("TextButton")
        self.skip_button.clicked.connect(self.reject)
        btn_row.addWidget(self.skip_button)
        btn_row.addStretch(1)

        self.back_button = QPushButton("Back", self)
        self.back_button.clicked.connect(self._on_back)
        self.back_button.setEnabled(False)
        btn_row.addWidget(self.back_button)

        self.next_button = QPushButton("Next", self)
        self.next_button.setObjectName("PrimaryButton")
        self.next_button.setMinimumWidth(124)
        self.back_button.setMinimumWidth(88)
        self.next_button.setDefault(True)
        self.next_button.clicked.connect(self._on_next_or_finish)
        btn_row.addWidget(self.next_button)
        root.addLayout(btn_row)

    def _show_step(self, current: int) -> None:
        for index, label in enumerate(self.step_labels):
            label.setProperty("current", index == current)
            label.style().unpolish(label)
            label.style().polish(label)

    @property
    def result_preferences(self) -> AppPreferences | None:
        return self._result_prefs

    def _on_browse(self) -> None:
        start = self.archive_dir_input.text().strip() or str(self._paths.default_archive_dir)
        chosen = QFileDialog.getExistingDirectory(
            self,
            "Select Default Archive Output Folder",
            start,
            QFileDialog.Option.ShowDirsOnly,
        )
        if chosen:
            self.archive_dir_input.setText(chosen)

    def _on_back(self) -> None:
        idx = max(0, self.stack.currentIndex() - 1)
        self.stack.setCurrentIndex(idx)
        self._sync_buttons()

    def _verify_archive_dir(self) -> Path | None:
        raw = self.archive_dir_input.text().strip()
        if not raw:
            QMessageBox.warning(self, "Invalid Directory", "Please select a non-empty archive folder.")
            return None
        target = Path(raw).expanduser()
        try:
            target.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=target, prefix=".scrawl-write-", delete=True) as fh:
                fh.write(b"")
                fh.flush()
        except OSError as exc:
            QMessageBox.warning(
                self,
                "Directory Not Writable",
                f"Cannot write to '{target}': {exc}",
            )
            return None
        return target

    def _sync_buttons(self) -> None:
        idx = self.stack.currentIndex()
        self.back_button.setEnabled(idx > 0)
        self.next_button.setText("Save settings" if idx == 2 else "Next")
        if idx == 2:
            mode_text = (
                "Portable (application folder)" if self._paths.portable else "Installed (user profile)"
            )
            self.summary_view.setPlainText(
                f"Mode: {mode_text}\n"
                f"Config file: {self._paths.config_file}\n"
                f"Archive folder: {self.archive_dir_input.text().strip()}\n"
                f"Reversible filenames: {'Enabled' if self.reversible_checkbox.isChecked() else 'Minimal'}\n"
                f"Theme: {self.theme_combo.currentText()}"
            )

    def _on_next_or_finish(self) -> None:
        idx = self.stack.currentIndex()
        if idx == 0 and self._verify_archive_dir() is None:
            return
        if idx < 2:
            self.stack.setCurrentIndex(idx + 1)
            self._sync_buttons()
            return
        chosen_dir = self._verify_archive_dir()
        if chosen_dir is None:
            return
        self._result_prefs = AppPreferences(
            first_run_completed=True,
            default_archive_dir=str(chosen_dir),
            reversible_transliteration=self.reversible_checkbox.isChecked(),
            theme=str(self.theme_combo.currentData() or "system"),
        )
        self.accept()
