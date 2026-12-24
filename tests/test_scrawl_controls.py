"""Protect the setup and desktop controls against clipping and disappearing focus."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication

from ctfd_scrawl.gui.first_run import FirstRunDialog
from ctfd_scrawl.gui.theme import ThemePicker, load_theme_tokens
from ctfd_scrawl.paths import AppPreferences, resolve_runtime_paths

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(scope="module")
def application() -> QApplication:
    app = QApplication.instance() or QApplication([])
    assert isinstance(app, QApplication)
    return app


@pytest.mark.parametrize("theme", ["parchment", "mahogany"])
def test_setup_controls_and_path_review(application: QApplication, tmp_path: Path, theme: str) -> None:
    paths = resolve_runtime_paths(app_dir=tmp_path, force_portable=True)
    wizard = FirstRunDialog(paths, AppPreferences(theme=theme))
    try:
        wizard.resize(480, 424)
        wizard.show()
        application.processEvents()
        assert wizard.archive_dir_input.height() == wizard.browse_button.height() >= 40
        assert wizard.skip_button.height() == wizard.back_button.height() == wizard.next_button.height()
        assert wizard.archive_dir_input.accessibleName()
        assert wizard.theme_combo.accessibleName()
        assert isinstance(wizard.theme_combo, ThemePicker)
        assert wizard.next_button.isDefault()
        wizard.next_button.click()
        application.processEvents()
        assert wizard.stack.currentIndex() == 1
        assert wizard.theme_combo.height() == wizard.reversible_checkbox.height() >= 40
        assert wizard.reversible_checkbox.width() >= wizard.reversible_checkbox.sizeHint().width()
        for label in wizard.step_labels:
            assert label.width() >= label.sizeHint().width()
        assert wizard.step_labels[1].property("current")
        assert wizard.stack.currentWidget().rect().contains(wizard.theme_combo.geometry())

        # Do not create the synthetic long path on disk or invoke a network operation.
        path = str(tmp_path / ("x" * 300) / "A&B")
        wizard.archive_dir_input.setText(path)
        wizard.next_button.click()
        application.processEvents()
        assert wizard.stack.currentIndex() == 2
        assert wizard.minimumSizeHint().width() <= 480
        assert wizard.width() == 480
        assert wizard.summary_view.isReadOnly()
        assert path in wizard.summary_view.toPlainText()
        assert wizard.summary_view.horizontalScrollBar().maximum() == 0
        assert wizard.summary_view.tabChangesFocus()
        assert wizard.step_labels[2].property("current")
        wizard.back_button.click()
        wizard.back_button.click()
        assert wizard.archive_dir_input.text() == path
        wizard.skip_button.click()
        assert wizard.result_preferences is None
    finally:
        wizard.close()
        application.processEvents()


@pytest.mark.parametrize("theme", ["parchment", "mahogany"])
def test_keyboard_focus_preserves_size_and_has_visible_ring(
    application: QApplication, tmp_path: Path, theme: str
) -> None:
    tokens = load_theme_tokens(theme)
    paths = resolve_runtime_paths(app_dir=tmp_path, force_portable=True)
    wizard = FirstRunDialog(paths, AppPreferences(theme=theme))
    try:
        wizard.show()
        application.processEvents()
        for field in (wizard.archive_dir_input, wizard.browse_button, wizard.skip_button, wizard.next_button):
            before = field.geometry()
            field.setFocus(Qt.FocusReason.TabFocusReason)
            application.processEvents()
            assert wizard.focusWidget() is field
            assert field.geometry() == before
            frame = field.grab().toImage()
            expected = tokens["ink"] if field == wizard.next_button else tokens["accent"]
            assert frame.pixelColor(frame.width() // 2, 0) == QColor(expected)
            assert frame.pixelColor(frame.width() // 2, 1) == QColor(expected)
    finally:
        wizard.close()
        application.processEvents()
