"""Tests for runtime path resolution, portable mode isolation, and the First-Run Wizard."""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication

from ctfd_scrawl.gui.first_run import FirstRunDialog
from ctfd_scrawl.gui.main_window import MainWindow
from ctfd_scrawl.paths import (
    AppPreferences,
    ensure_writable_config_dir,
    load_preferences,
    resolve_runtime_paths,
    save_preferences,
)
from ctfd_scrawl.secrets import KeyringStore

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def test_portable_flag_beats_os_directories_and_disables_keyring(tmp_path: Path) -> None:
    app_dir = tmp_path / "portable-app"
    app_dir.mkdir()
    (app_dir / "portable.flag").write_text("", encoding="utf-8")
    fake_home = tmp_path / "user-home"
    fake_home.mkdir()

    paths = resolve_runtime_paths(
        app_dir=app_dir,
        platform="win32",
        env={"APPDATA": str(fake_home / "AppData" / "Roaming")},
        home_dir=fake_home,
    )
    assert paths.portable is True
    assert paths.config_dir == app_dir / "config"
    assert paths.config_file == app_dir / "config" / "config.json"
    assert not (fake_home / "AppData" / "Roaming" / "ctfd-dabadaba-scrawl").exists()

    keyring = KeyringStore(portable_mode=True)
    assert keyring.is_available() is False
    saved, msg = keyring.save_key("https://ctf.example.invalid", "secret-token")
    assert saved is False
    assert "Portable mode" in msg
    assert keyring.load_key("https://ctf.example.invalid") is None


def test_installed_paths_follow_xdg_and_appdata(tmp_path: Path) -> None:
    app_dir = tmp_path / "installed-app"
    app_dir.mkdir()
    fake_home = tmp_path / "home"

    linux_paths = resolve_runtime_paths(
        app_dir=app_dir,
        platform="linux",
        env={"XDG_CONFIG_HOME": str(tmp_path / "xdg-cfg")},
        home_dir=fake_home,
    )
    assert linux_paths.portable is False
    assert linux_paths.config_dir == tmp_path / "xdg-cfg" / "ctfd-dabadaba-scrawl"

    win_paths = resolve_runtime_paths(
        app_dir=app_dir,
        platform="win32",
        env={
            "APPDATA": str(tmp_path / "Roaming"),
            "LOCALAPPDATA": str(tmp_path / "Local"),
        },
        home_dir=fake_home,
    )
    assert win_paths.portable is False
    assert win_paths.config_dir == tmp_path / "Roaming" / "ctfd-dabadaba-scrawl"
    assert win_paths.logs_dir == tmp_path / "Local" / "ctfd-dabadaba-scrawl" / "logs"


def test_portable_read_only_directory_refuses_silent_fallback(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _deny_write(*args, **kwargs):
        raise PermissionError("simulated read-only directory")

    blocked_dir = tmp_path / "blocked-portable"
    blocked_dir.mkdir()
    (blocked_dir / "portable.flag").write_text("", encoding="utf-8")
    blocked_paths = resolve_runtime_paths(app_dir=blocked_dir, home_dir=tmp_path / "home")
    with monkeypatch.context() as mp:
        mp.setattr(tempfile, "NamedTemporaryFile", _deny_write)
        with pytest.raises(RuntimeError, match="not writable"):
            ensure_writable_config_dir(blocked_paths)

    if sys.platform == "win32" or getattr(os, "geteuid", lambda: 1)() == 0:
        return
    ro_dir = tmp_path / "readonly-portable"
    ro_dir.mkdir()
    (ro_dir / "portable.flag").write_text("", encoding="utf-8")
    ro_dir.chmod(0o555)
    try:
        paths = resolve_runtime_paths(app_dir=ro_dir, home_dir=tmp_path / "home")
        with pytest.raises(RuntimeError, match="not writable"):
            ensure_writable_config_dir(paths)
    finally:
        ro_dir.chmod(0o755)


def test_first_run_wizard_persists_preferences_and_preseeded_mainwindow(tmp_path: Path) -> None:
    app = QApplication.instance() or QApplication([])
    app_dir = tmp_path / "portable-gui"
    app_dir.mkdir()
    (app_dir / "portable.flag").write_text("", encoding="utf-8")
    paths = resolve_runtime_paths(app_dir=app_dir, home_dir=tmp_path / "home")

    archive_dest = tmp_path / "chosen-archives"
    dialog = FirstRunDialog(paths, load_preferences(paths))
    try:
        dialog.archive_dir_input.setText(str(archive_dest))
        dialog.next_button.click()
        assert dialog.stack.currentIndex() == 1
        mahogany_idx = dialog.theme_combo.findData("mahogany")
        dialog.theme_combo.setCurrentIndex(mahogany_idx)
        dialog.next_button.click()
        assert dialog.stack.currentIndex() == 2
        dialog.next_button.click()
        assert dialog.result_preferences is not None
        save_preferences(paths, dialog.result_preferences)
    finally:
        dialog.close()
        app.processEvents()

    loaded = load_preferences(paths)
    assert loaded.first_run_completed is True
    assert loaded.default_archive_dir == str(archive_dest)
    assert loaded.theme == "mahogany"
    assert loaded.reversible_transliteration is True
    assert archive_dest.is_dir()

    window = MainWindow(runtime_paths=paths, base_backoff_seconds=0.01)
    try:
        assert window.path_input.text() == str(archive_dest)
        assert window.save_keyring_checkbox.isEnabled() is False
        assert window.theme_combo.currentData() == "mahogany"
    finally:
        window.close()
        app.processEvents()

    # Verify save_preferences cleanly overwrites with AppPreferences changes.
    save_preferences(
        paths,
        AppPreferences(
            first_run_completed=True,
            default_archive_dir=str(archive_dest),
            reversible_transliteration=True,
            theme="parchment",
        ),
    )
    assert load_preferences(paths).theme == "parchment"
