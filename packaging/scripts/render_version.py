#!/usr/bin/env python3
"""Verify single-source version parity and render generated Windows metadata files."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tools"))
import version_code  # noqa: E402  # Resolve the companion modules relative to this entry point.

OUT_DEFAULT = REPO_ROOT / "packaging" / "windows" / "generated"


def read_version_identity() -> tuple[str, int, tuple[int, int, int, int]]:
    raw_name = (REPO_ROOT / "version.txt").read_text(encoding="utf-8").strip()
    ver_name, ver_code = version_code.resolve_version(raw_name)
    base = ver_name.split("-", 1)[0]
    major, minor, _patch = (int(part) for part in base.split("."))
    return ver_name, ver_code, (major, minor, (ver_code // 100) % 100, ver_code % 100)


def check_packaging_parity(ver_name: str, ver_code: int) -> list[str]:
    errors: list[str] = []
    pkgbuild = REPO_ROOT / "packaging" / "arch" / "PKGBUILD"
    if pkgbuild.is_file():
        txt = pkgbuild.read_text(encoding="utf-8")
        m = re.search(r"^pkgver=([^\n]+)$", txt, re.M)
        if not m or m.group(1).strip() != ver_name.replace("-dev.", "_dev."):
            errors.append(f"PKGBUILD pkgver mismatch (expected {ver_name})")

    nfpm = REPO_ROOT / "packaging" / "linux" / "nfpm.yaml"
    if nfpm.is_file():
        txt = nfpm.read_text(encoding="utf-8")
        m = re.search(r'^version:\s*["\']?([^"\'\n]+)["\']?$', txt, re.M)
        if not m or m.group(1).strip() != ver_name:
            errors.append(f"nfpm.yaml version mismatch (expected {ver_name})")

    init_py = (REPO_ROOT / "src" / "ctfd_scrawl" / "__init__.py").read_text(encoding="utf-8")
    if f'__version__ = "{ver_name}"' not in init_py or f"__version_code__ = {ver_code}" not in init_py:
        errors.append("src/ctfd_scrawl/__init__.py version/version_code disagrees with version.txt")
    return errors


def render_license_rtf(license_path: Path) -> str:
    raw = license_path.read_text(encoding="utf-8").strip()
    escaped = raw.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")
    lines = [line + r"\par" if line else r"\par" for line in escaped.splitlines()]
    body = "\n".join(lines)
    return (
        r"{\rtf1\ansi\deff0"
        r"{\fonttbl{\f0 Segoe UI;}}"
        r"\fs20 " + body + "\n}\n"
    )


def render_pyinstaller_version_info(ver_name: str, ver_code: int, quad: tuple[int, int, int, int]) -> str:
    q = ", ".join(str(x) for x in quad)
    return f"""VSVersionInfo(
  ffi=FixedFileInfo(
    filevers=({q}),
    prodvers=({q}),
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=[
    StringFileInfo([
      StringTable(
        '040904B0',
        [
          StringStruct('CompanyName', 'PoloTheFirst'),
          StringStruct('FileDescription', 'CTFd Dabadaba Scrawl ({ver_name} / {ver_code})'),
          StringStruct('FileVersion', '{quad[0]}.{quad[1]}.{quad[2]}.{quad[3]}'),
          StringStruct('InternalName', 'ctfd-dabadaba-scrawl'),
          StringStruct('LegalCopyright', 'MIT License - Copyright (c) 2026 PoloTheFirst'),
          StringStruct('OriginalFilename', 'ctfd-dabadaba-scrawl.exe'),
          StringStruct('ProductName', 'CTFd Dabadaba Scrawl'),
          StringStruct('ProductVersion', '{ver_name}')
        ]
      )
    ]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""


def render_changelog_snippet(ver_name: str) -> str:
    raw = (REPO_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    marker = f"## v{ver_name} "
    lines = raw.splitlines()
    start = next((i for i, line in enumerate(lines) if line.startswith(marker)), None)
    if start is None:
        return f"## v{ver_name}\n"
    end = next(
        (i for i in range(start + 1, len(lines)) if lines[i].startswith("## v")),
        len(lines),
    )
    return "\n".join(lines[start:end]).strip() + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify packaging manifests match version.txt.")
    parser.add_argument("--out-dir", type=Path, default=OUT_DEFAULT)
    args = parser.parse_args(argv)

    ver_name, ver_code, quad = read_version_identity()
    errors = check_packaging_parity(ver_name, ver_code)
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    if args.check:
        print(f"OK: {ver_name} ({ver_code})")
        return 0

    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / "License.rtf").write_text(
        render_license_rtf(REPO_ROOT / "LICENSE"),
        encoding="utf-8",
    )
    (args.out_dir / "version_info.txt").write_text(
        render_pyinstaller_version_info(ver_name, ver_code, quad),
        encoding="utf-8",
    )
    (args.out_dir / "RELEASE_NOTES.md").write_text(
        render_changelog_snippet(ver_name),
        encoding="utf-8",
    )
    print(f"RENDERED packaging metadata for {ver_name} ({ver_code}) in {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
