"""Skippable in-app First-Run Setup Wizard (Linux native & Windows Portable builds)."""

from __future__ import annotations

import tempfile
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from .. import APP_NAME, __version__, __version_code__
from ..paths import AppPreferences, RuntimePaths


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
        self.setMinimumSize(660, 430)
        self.resize(780, 466)

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(12)

        mode_label = "Portable Mode (isolated folder)" if runtime_paths.portable else "Standard Mode"
        self.header_label = QLabel(f"Welcome to {APP_NAME} ({mode_label})", self)
        self.header_label.setObjectName("AppTitle")
        root.addWidget(self.header_label)

        self.subtitle_label = QLabel(
            "Configure your default challenge archive folder and preferences. "
            "You can return to Setup at any time.",
            self,
        )
        self.subtitle_label.setObjectName("MutedText")
        self.subtitle_label.setWordWrap(True)
        root.addWidget(self.subtitle_label)

        self.stack = QStackedWidget(self)
        content = QHBoxLayout()
        content.setSpacing(14)
        rail = QFrame(self)
        rail.setObjectName("StepRail")
        steps = QVBoxLayout(rail)
        steps.setContentsMargins(12, 18, 12, 18)
        self.step_labels = []
        for number, text in enumerate(("Destination", "Preferences", "Review"), 1):
            label = QLabel(f"{number}   {text}", rail)
            label.setObjectName("StepLabel")
            self.step_labels.append(label)
            steps.addWidget(label)
        steps.addStretch()
        content.addWidget(rail)
        content.addWidget(self.stack, 1)
        root.addLayout(content, 1)
        self.stack.currentChanged.connect(self._show_step)
        self._show_step(0)

        # Page 0: Archive storage folder
        page0 = QFrame(self.stack)
        page0.setObjectName("Card")
        p0_layout = QVBoxLayout(page0)
        p0_layout.setContentsMargins(16, 14, 16, 14)
        p0_layout.setSpacing(10)
        p0_title = QLabel("Step 1 of 3 — Default Archive Output Folder", page0)
        p0_title.setObjectName("SectionTitle")
        p0_layout.addWidget(p0_title)
        p0_desc = QLabel(
            "Choose the parent directory where downloaded CTFd competition archives are saved.",
            page0,
        )
        p0_desc.setWordWrap(True)
        p0_layout.addWidget(p0_desc)

        dir_row = QHBoxLayout()
        default_dir = current_prefs.default_archive_dir or str(runtime_paths.default_archive_dir)
        self.archive_dir_input = QLineEdit(default_dir, page0)
        self.browse_button = QPushButton("Browse…", page0)
        self.browse_button.clicked.connect(self._on_browse)
        dir_row.addWidget(self.archive_dir_input, 1)
        dir_row.addWidget(self.browse_button)
        p0_layout.addLayout(dir_row)
        p0_layout.addStretch(1)
        self.stack.addWidget(page0)

        # Page 1: Sanitization & Theme
        page1 = QFrame(self.stack)
        page1.setObjectName("Card")
        p1_layout = QVBoxLayout(page1)
        p1_layout.setContentsMargins(16, 14, 16, 14)
        p1_layout.setSpacing(10)
        p1_title = QLabel("Step 2 of 3 — Filename Sanitization & Theme", page1)
        p1_title.setObjectName("SectionTitle")
        p1_layout.addWidget(p1_title)

        self.reversible_checkbox = QCheckBox(
            "Enable reversible Linux / Windows / Discord bijective filename transliteration (Recommended)",
            page1,
        )
        self.reversible_checkbox.setChecked(current_prefs.reversible_transliteration)
        p1_layout.addWidget(self.reversible_checkbox)

        theme_row = QHBoxLayout()
        theme_row.addWidget(QLabel("Default Theme:", page1))
        self.theme_combo = QComboBox(page1)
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
        p2_layout.setContentsMargins(16, 14, 16, 14)
        p2_layout.setSpacing(10)
        p2_title = QLabel("Review settings", page2)
        p2_title.setObjectName("SectionTitle")
        p2_layout.addWidget(p2_title)

        self.summary_label = QLabel("", page2)
        self.summary_label.setObjectName("MonoPreview")
        self.summary_label.setWordWrap(True)
        self.summary_label.setTextFormat(Qt.TextFormat.PlainText)
        p2_layout.addWidget(self.summary_label)
        p2_layout.addStretch(1)
        self.stack.addWidget(page2)

        # Footer controls
        btn_row = QHBoxLayout()
        self.skip_button = QPushButton("Skip for Now", self)
        self.skip_button.clicked.connect(self.reject)
        btn_row.addWidget(self.skip_button)
        btn_row.addStretch(1)

        self.back_button = QPushButton("Back", self)
        self.back_button.clicked.connect(self._on_back)
        self.back_button.setEnabled(False)
        btn_row.addWidget(self.back_button)

        self.next_button = QPushButton("Next", self)
        self.next_button.setObjectName("PrimaryButton")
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
        self.next_button.setText("Finish && Save" if idx == 2 else "Next")
        if idx == 2:
            mode_text = (
                "Portable (writes strictly inside application directory)"
                if self._paths.portable
                else "Installed (OS user config)"
            )
            self.summary_label.setText(
                f"Mode: {mode_text}\n"
                f"Config file: {self._paths.config_file}\n"
                f"Archive folder: {self.archive_dir_input.text().strip()}\n"
                f"Reversible transliteration: {'Enabled' if self.reversible_checkbox.isChecked() else 'Minimal'}\n"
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
