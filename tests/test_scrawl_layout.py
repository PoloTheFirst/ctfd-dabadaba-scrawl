"""Scrawl layout checks with a local form and no worker or host keyring."""

from __future__ import annotations

import os
from collections.abc import Iterator

import pytest
from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QWidget

from ctfd_scrawl.gui.main_window import MainWindow

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(scope="module")
def application() -> QApplication:
    app = QApplication.instance() or QApplication([])
    assert isinstance(app, QApplication)
    return app


@pytest.fixture(params=("parchment", "mahogany"))
def window(application: QApplication, request: pytest.FixtureRequest) -> Iterator[MainWindow]:
    view = MainWindow()
    view.apply_theme(request.param)
    view.show()
    application.processEvents()
    yield view
    view.close()
    application.processEvents()


def bounds(widget: QWidget) -> QRect:
    return QRect(widget.mapTo(widget.window(), QPoint()), widget.size())


def test_resize_across_compact_breakpoints(application: QApplication, window: MainWindow) -> None:
    for width, height in ((1280, 800), (960, 640), (800, 640), (1440, 900), (960, 640)):
        window.resize(width, height)
        application.processEvents()
        assert window.width() == width and window.height() == height
        assert not window._form_scroll.horizontalScrollBar().maximum()
        assert not window._form_scroll.verticalScrollBar().maximum()
        assert not window.challenge_table.horizontalScrollBar().maximum()
        for left, right in (
            (window.url_input, window.folder_input),
            (window.api_key_input, window.path_input),
            (window.toggle_key_button, window.browse_button),
            (window.save_keyring_checkbox, window.incremental_radio),
            (window.clear_keyring_button, window.overwrite_radio),
            (window.url_preview_label, window.destination_hint),
            (window.challenge_table, window.log_view),
        ):
            assert bounds(left).top() == bounds(right).top()
            assert bounds(left).bottom() == bounds(right).bottom()
        assert abs(window.api_key_input.width() - window.path_input.width()) <= 1
        assert bounds(window.status_label).left() == bounds(window.form_hint).left()
        assert bounds(window.status_label).bottom() < bounds(window.form_hint).top()
        assert bounds(window.version_pill).right() < bounds(window.theme_combo).left()
        assert bounds(window.start_button).right() == bounds(window.folder_input).right()
        assert bounds(window.challenge_table).left() == bounds(window.url_input).left()
        assert bounds(window.log_view).right() == bounds(window.folder_input).right()


def test_keyboard_scrolls_only_inputs(application: QApplication, window: MainWindow) -> None:
    window.resize(800, 560)
    window.banner.show_message("warn", "Please check the destination.")
    window.theme_combo.setFocus()
    application.processEvents()
    viewport = window._form_scroll.viewport()
    start = bounds(window.start_button)
    assert window.rect().contains(start)
    assert window._form_scroll.verticalScrollBar().maximum() > 0
    for target in (
        window.setup_button,
        window.banner.focusProxy(),
        window.url_input,
        window.api_key_input,
        window.toggle_key_button,
        window.save_keyring_checkbox,
        window.clear_keyring_button,
        window.folder_input,
        window.path_input,
        window.browse_button,
        window.incremental_radio,
        window.forget_button,
        window.start_button,
    ):
        QTest.keyClick(window.focusWidget(), Qt.Key.Key_Tab)
        application.processEvents()
        assert window.focusWidget() is target
        if viewport.isAncestorOf(target):
            assert bounds(viewport).contains(bounds(target))
        assert bounds(window.start_button) == start
    QTest.keyClick(window.start_button, Qt.Key.Key_Escape)
    application.processEvents()
    assert not window.banner.isVisible()


def test_preview_retains_full_value(application: QApplication, window: MainWindow) -> None:
    window.resize(800, 640)
    message = "Saving " + "A long event title " * 12
    window._on_progress_updated(1, 3, message)
    application.processEvents()
    label = window.status_label
    assert label.fontMetrics().horizontalAdvance(message) > label.width()
    assert label.text() == label.toolTip() == message
    assert bounds(label).right() < bounds(window.forget_button).left()
    assert window.rect().contains(bounds(window.start_button))


@pytest.mark.parametrize("edge", ("top", "bottom"))
def test_focus_reveals_the_entire_field(application: QApplication, window: MainWindow, edge: str) -> None:
    window.resize(800, 560)
    window.banner.show_message("warn", "Please check the destination.")
    window.theme_combo.setFocus()
    application.processEvents()
    viewport = window._form_scroll.viewport()
    bar = window._form_scroll.verticalScrollBar()
    target = window.folder_input if edge == "top" else window.incremental_radio
    if edge == "top":
        bar.setValue(bar.value() + bounds(target).top() - bounds(viewport).top() + 3)
    else:
        bar.setValue(bar.value() + bounds(target).bottom() - bounds(viewport).bottom() - 3)
    application.processEvents()
    assert not bounds(viewport).contains(bounds(target))
    target.setFocus(Qt.FocusReason.TabFocusReason)
    application.processEvents()
    assert window.focusWidget() is target
    assert bounds(viewport).contains(bounds(target))
