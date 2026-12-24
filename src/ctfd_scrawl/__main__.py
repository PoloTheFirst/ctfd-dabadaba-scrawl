"""Application entry point for CTFd Dabadaba Scrawl."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import APP_ID, APP_NAME, __version__, __version_code__
from .paths import ensure_writable_config_dir, resolve_runtime_paths

_WIN_MUTEX_HANDLE = None


def _acquire_windows_mutex() -> None:
    """Create the named Windows mutex checked by Inno Setup / MSI installers."""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        global _WIN_MUTEX_HANDLE
        _WIN_MUTEX_HANDLE = ctypes.windll.kernel32.CreateMutexW(None, False, "OnlineP2ndCtfdScrawlMutex")
    except (ImportError, OSError, AttributeError):
        # Failure to create the optional Windows mutex must not block startup.
        return


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ctfd-dabadaba-scrawl",
        description="Archive CTFd API v1 competitions with lossless cross-platform filenames.",
    )
    parser.add_argument(
        "--version",
        action="store_true",
        help="Print version name and 7-digit BCM version code and exit.",
    )
    parser.add_argument(
        "--portable",
        action="store_true",
        help="Store config and logs strictly beside the executable (zero OS profile writes).",
    )
    parser.add_argument(
        "--no-first-run",
        action="store_true",
        help="Skip the in-app First-Run Setup Wizard cleanly.",
    )
    parser.add_argument(
        "--config-dir",
        type=Path,
        default=None,
        help="Override configuration directory for testing or custom deployments.",
    )
    parser.add_argument("--preview-output", type=Path, help="Check an existing parent directory offline.")
    parser.add_argument("--folder", help="Folder name for the local output preview.")
    parser.add_argument("--json", action="store_true", help="Print the offline preview as JSON.")
    args, qt_args = parser.parse_known_args(argv)
    if args.preview_output is not None or args.folder is not None or args.json:
        if args.preview_output is None or args.folder is None or qt_args:
            parser.error("Use --preview-output PATH --folder NAME [--json].")
        from .output_plan import preview_output

        report = preview_output(args.preview_output, args.folder)
        if args.json:
            print(json.dumps(report, ensure_ascii=True))
        else:
            print(report["code"], report.get("index", ""), report["next"])
        return 0 if report["ok"] else 1
    if args.version:
        print(f"{APP_NAME} v{__version__} ({__version_code__})")
        return 0

    runtime_paths = resolve_runtime_paths(
        force_portable=args.portable,
        config_dir_override=args.config_dir,
    )

    from PySide6.QtGui import QGuiApplication, QIcon
    from PySide6.QtWidgets import QApplication, QMessageBox

    from .gui.main_window import MainWindow
    from .gui.theme import locate_repo_asset

    _acquire_windows_mutex()
    app = QApplication([sys.argv[0], *qt_args])
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_NAME)
    app.setApplicationVersion(__version__)
    # Match Freedesktop .desktop filename and Icon=/StartupWMClass= byte-for-byte on Wayland.
    QGuiApplication.setDesktopFileName(APP_ID)
    logo_path = locate_repo_asset("branding/source/ctfd-dabadaba-scrawl-logo.png")
    if logo_path is not None:
        app.setWindowIcon(QIcon(str(logo_path)))

    try:
        ensure_writable_config_dir(runtime_paths)
    except RuntimeError as exc:
        QMessageBox.critical(None, f"{APP_NAME} — Configuration Error", str(exc))
        return 2

    window = MainWindow(runtime_paths=runtime_paths)
    window.show()
    window.maybe_run_first_run(no_first_run=args.no_first_run)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
