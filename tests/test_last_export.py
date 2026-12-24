"""Remember a form across launches without saving the credential or starting a job."""

import json
from pathlib import Path
from urllib.parse import urlunsplit

import pytest
from PySide6.QtWidgets import QApplication

from ctfd_scrawl.gui.main_window import MainWindow
from ctfd_scrawl.paths import resolve_runtime_paths
from test_gui_headless import _MemoryOnlyKeyring


@pytest.fixture(scope="module")
def app() -> QApplication:
    return QApplication.instance() or QApplication([])


def test_restore_then_forget(tmp_path: Path, app: QApplication) -> None:
    paths = resolve_runtime_paths(config_dir_override=tmp_path)
    keyring = _MemoryOnlyKeyring()
    form = MainWindow(runtime_paths=paths, keyring_store=keyring)
    form.url_input.setText("https://demo.invalid/spring/challenges?key=private#other")
    form.folder_input.setText("Spring 2026")
    form.path_input.setText(str(tmp_path))
    form.api_key_input.setText("secret-value")
    form.overwrite_radio.setChecked(True)
    form.close()
    saved = tmp_path / "last-export.json"
    assert json.loads(saved.read_text()) == {
        "schema": 1,
        "url": "https://demo.invalid/spring",
        "folder": "Spring 2026",
        "parent": str(tmp_path),
    }
    form = MainWindow(runtime_paths=paths, keyring_store=keyring)
    assert form.url_input.text() == "https://demo.invalid/spring"
    assert form.folder_input.text() == "Spring 2026"
    assert form.path_input.text() == str(tmp_path)
    assert form.api_key_input.text() == ""
    assert form.incremental_radio.isChecked()
    assert form._worker is None
    form.forget_button.click()
    form.close()
    assert not saved.exists()


def test_portable_corrupt_and_private_inputs(tmp_path: Path, app: QApplication) -> None:
    paths = resolve_runtime_paths(app_dir=tmp_path, force_portable=True)
    paths.config_dir.mkdir(exist_ok=True)
    saved = paths.config_dir / "last-export.json"
    saved.write_text("{")
    form = MainWindow(runtime_paths=paths, keyring_store=_MemoryOnlyKeyring())
    assert not form.url_input.text()
    form.url_input.setText(urlunsplit(("https", "user:private@demo.invalid", "", "", "")))
    form.api_key_input.setText("private")
    form.folder_input.setText("private")
    form.close()
    assert "private" not in saved.read_text()
    assert not json.loads(saved.read_text())["url"]
