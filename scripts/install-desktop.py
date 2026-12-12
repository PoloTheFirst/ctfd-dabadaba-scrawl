#!/usr/bin/env python3
"""Install the CTFd Dabadaba Scrawl desktop launcher and hicolor icons for the current user."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
from pathlib import Path

APP_ID = "online.p2nd.ctfd-dabadaba-scrawl"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")),
        help="Target XDG data directory (default: $XDG_DATA_HOME or ~/.local/share).",
    )
    parser.add_argument(
        "--exec-cmd",
        default="ctfd-dabadaba-scrawl",
        help="Command to write into Exec= (default: ctfd-dabadaba-scrawl).",
    )
    args = parser.parse_args()

    repo = Path(__file__).resolve().parents[1]
    data_dir = args.data_dir.expanduser().resolve()
    apps_dir = data_dir / "applications"
    hicolor_dest = data_dir / "icons" / "hicolor"
    hicolor_src = repo / "branding" / "dist" / "linux" / "hicolor"

    apps_dir.mkdir(parents=True, exist_ok=True)
    desktop_src = repo / "packaging" / f"{APP_ID}.desktop"
    desktop_text = desktop_src.read_text(encoding="utf-8")
    if args.exec_cmd != "ctfd-dabadaba-scrawl":
        desktop_text = desktop_text.replace("Exec=ctfd-dabadaba-scrawl", f"Exec={args.exec_cmd}", 1)
    desktop_dest = apps_dir / f"{APP_ID}.desktop"
    desktop_dest.write_text(desktop_text, encoding="utf-8")

    if hicolor_src.is_dir():
        for icon in hicolor_src.rglob("*"):
            if icon.is_file():
                rel = icon.relative_to(hicolor_src)
                target = hicolor_dest / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(icon, target)

    for cmd in (
        ["gtk-update-icon-cache", "-qtf", str(hicolor_dest)],
        ["update-desktop-database", "-q", str(apps_dir)],
        ["kbuildsycoca6", "--noincremental"],
    ):
        if executable := shutil.which(cmd[0]):
            subprocess.run([executable, *cmd[1:]], check=False)  # noqa: S603  # Fixed cache tools and argument vectors.

    print(f"Installed desktop entry to {desktop_dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
