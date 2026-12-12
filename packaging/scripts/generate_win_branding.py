#!/usr/bin/env python3
"""Generate Windows .ico and Inno/WiX installer bitmaps from branding/source/ctfd-dabadaba-scrawl-logo.png."""

from __future__ import annotations

import argparse
import os
import struct
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QBuffer, QIODevice, QRect, Qt
from PySide6.QtGui import QColor, QImage, QPainter

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SOURCE = REPO_ROOT / "branding" / "source" / "ctfd-dabadaba-scrawl-logo.png"
DEFAULT_OUT = REPO_ROOT / "packaging" / "windows" / "generated"
ICO_SIZES = (16, 24, 32, 48, 64, 128, 256)

# Atelier Sophie Parchment colors for crisp installer banner art
PAPER = QColor("#fbf6ec")
PAPER_RAISED = QColor("#f4ead7")
RULE = QColor("#d6c2a3")
ACCENT = QColor("#8f3f2c")


def _png_bytes(image: QImage, size: int) -> bytes:
    scaled = image.scaled(
        size,
        size,
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )
    buf = QBuffer()
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    scaled.save(buf, "PNG")
    data = bytes(buf.data())
    buf.close()
    return data


def write_multi_ico(source_png: Path, out_ico: Path) -> None:
    """Write a PNG-compressed multi-resolution Windows ICO container."""
    src = QImage(str(source_png))
    if src.isNull():
        raise RuntimeError(f"Failed to load logo image: {source_png}")
    frames = [(sz, _png_bytes(src, sz)) for sz in ICO_SIZES]
    header = struct.pack("<HHH", 0, 1, len(frames))
    offset = 6 + 16 * len(frames)
    entries: list[bytes] = []
    payloads: list[bytes] = []
    for sz, png in frames:
        dim = 0 if sz >= 256 else sz
        entries.append(struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(png), offset))
        payloads.append(png)
        offset += len(png)
    out_ico.parent.mkdir(parents=True, exist_ok=True)
    out_ico.write_bytes(b"".join([header, *entries, *payloads]))


def _render_banner_bmp(
    source: QImage,
    out_bmp: Path,
    width: int,
    height: int,
    *,
    vertical_accent: bool,
) -> None:
    canvas = QImage(width, height, QImage.Format.Format_RGB888)
    canvas.fill(PAPER)
    painter = QPainter(canvas)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

    if vertical_accent:
        # Left tall panel (Inno welcome/finish or WiX DialogBitmap left strip)
        strip_w = max(width // 3 if width > 250 else width, 120)
        painter.fillRect(0, 0, strip_w, height, PAPER_RAISED)
        painter.fillRect(0, 0, 6, height, ACCENT)
        painter.fillRect(strip_w - 1, 0, 1, height, RULE)
        logo_dim = min(strip_w - 28, height - 48, 120)
        logo_x = (strip_w - logo_dim) // 2
        logo_y = (height - logo_dim) // 2
    else:
        # Top compact banner strip (Inno small or WiX BannerBitmap)
        painter.fillRect(0, 0, width, height, PAPER_RAISED)
        painter.fillRect(0, height - 2, width, 2, ACCENT)
        logo_dim = max(height - 10, 32)
        logo_x = width - logo_dim - 8
        logo_y = (height - logo_dim) // 2

    scaled = source.scaled(
        logo_dim,
        logo_dim,
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )
    painter.drawImage(QRect(logo_x, logo_y, scaled.width(), scaled.height()), scaled)
    painter.end()

    out_bmp.parent.mkdir(parents=True, exist_ok=True)
    if not canvas.save(str(out_bmp), "BMP"):
        raise RuntimeError(f"Failed to save BMP banner: {out_bmp}")


def generate_all(source_png: Path, out_dir: Path) -> list[Path]:
    src = QImage(str(source_png))
    if src.isNull():
        raise RuntimeError(f"Invalid logo image: {source_png}")

    ico = out_dir / "ctfd-dabadaba-scrawl.ico"
    write_multi_ico(source_png, ico)

    targets = [
        (out_dir / "inno-wizard.bmp", 164, 314, True),
        (out_dir / "inno-small.bmp", 55, 58, False),
        (out_dir / "wix-banner.bmp", 493, 58, False),
        (out_dir / "wix-dialog.bmp", 493, 312, True),
    ]
    outputs = [ico]
    for path, w, h, vert in targets:
        _render_banner_bmp(src, path, w, h, vertical_accent=vert)
        outputs.append(path)
    return outputs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    written = generate_all(args.source, args.out_dir)
    for item in written:
        print(f"GENERATED {item}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
