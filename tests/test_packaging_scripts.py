"""Tests for Windows branding generation and single-source packaging metadata scripts."""

from __future__ import annotations

import importlib.util
import struct
from pathlib import Path

from PySide6.QtGui import QImage

REPO_ROOT = Path(__file__).resolve().parents[1]


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_render_version_parity_and_generated_metadata(tmp_path: Path) -> None:
    render_mod = _load_module(
        "render_version",
        REPO_ROOT / "packaging" / "scripts" / "render_version.py",
    )
    ver_name, ver_code, quad = render_mod.read_version_identity()
    assert ver_name == "1.0.10-dev.1"
    assert ver_code == 1000901
    assert quad == (1, 0, 9, 1)
    assert render_mod.check_packaging_parity(ver_name, ver_code) == []

    assert render_mod.main(["--out-dir", str(tmp_path)]) == 0
    rtf = (tmp_path / "License.rtf").read_text(encoding="utf-8")
    assert rtf.startswith(r"{\rtf1") and "MIT License" in rtf
    ver_info = (tmp_path / "version_info.txt").read_text(encoding="utf-8")
    assert "filevers=(1, 0, 9, 1)" in ver_info
    assert "1000901" in ver_info
    notes = (tmp_path / "RELEASE_NOTES.md").read_text(encoding="utf-8")
    assert f"## v{ver_name} " in notes


def test_generate_win_branding_creates_multi_ico_and_bmp_banners(tmp_path: Path) -> None:
    brand_mod = _load_module(
        "generate_win_branding",
        REPO_ROOT / "packaging" / "scripts" / "generate_win_branding.py",
    )
    src = REPO_ROOT / "branding" / "source" / "ctfd-dabadaba-scrawl-logo.png"
    outputs = brand_mod.generate_all(src, tmp_path)
    assert len(outputs) == 5

    ico_bytes = (tmp_path / "ctfd-dabadaba-scrawl.ico").read_bytes()
    reserved, ico_type, count = struct.unpack("<HHH", ico_bytes[:6])
    assert (reserved, ico_type, count) == (0, 1, 7)

    expected_dims = {
        "inno-wizard.bmp": (164, 314),
        "inno-small.bmp": (55, 58),
        "wix-banner.bmp": (493, 58),
        "wix-dialog.bmp": (493, 312),
    }
    for name, (w, h) in expected_dims.items():
        img = QImage(str(tmp_path / name))
        assert not img.isNull()
        assert (img.width(), img.height()) == (w, h)
