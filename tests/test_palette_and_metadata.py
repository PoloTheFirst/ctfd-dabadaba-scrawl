"""Verification tests for version parity, WCAG AA Sophie palette contrast, and desktop/logo hygiene."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PySide6.QtGui import QImage

from ctfd_scrawl import APP_ID, __version__, __version_code__
from ctfd_scrawl.gui.theme import load_theme_tokens

REPO_ROOT = Path(__file__).resolve().parents[1]


def _relative_luminance(hex_color: str) -> float:
    clean = hex_color.lstrip("#")
    r, g, b = (int(clean[i : i + 2], 16) / 255.0 for i in (0, 2, 4))

    def _linear(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * _linear(r) + 0.7152 * _linear(g) + 0.0722 * _linear(b)


def _contrast_ratio(fg: str, bg: str) -> float:
    l1 = _relative_luminance(fg)
    l2 = _relative_luminance(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def test_version_parity_across_code_and_manifests() -> None:
    version_txt = (REPO_ROOT / "version.txt").read_text(encoding="utf-8").strip()
    assert version_txt == __version__ == "1.0.10-dev.1"
    assert __version_code__ == 1000901

    versions_meta = json.loads((REPO_ROOT / "docs/_meta/versions.json").read_text(encoding="utf-8"))
    assert versions_meta["current"] == "1.0.10-dev.1"
    current_row = next(v for v in versions_meta["versions"] if v["id"] == "1.0.10-dev.1")
    assert current_row["versionCode"] == 1000901


def test_sophie_palette_wcag_aa_contrast_in_both_themes() -> None:
    pairs = (
        ("ink", "paper"),
        ("ink", "paperRaised"),
        ("ink", "paperSunken"),
        ("inkMuted", "paper"),
        ("onAccent", "accent"),
        ("onAccentSoft", "accentSoft"),
        ("ok", "okBg"),
        ("warn", "warnBg"),
        ("crit", "critBg"),
        ("info", "infoBg"),
    )
    for variant in ("parchment", "mahogany"):
        tokens = load_theme_tokens(variant, REPO_ROOT / "design/tokens.json")
        for fg, bg in pairs:
            ratio = _contrast_ratio(tokens[fg], tokens[bg])
            assert ratio >= 4.5, f"{variant} {fg}/{bg} contrast {ratio:.2f} < 4.5"


def test_desktop_entry_and_logo_icon_manifest_integrity() -> None:
    desktop = (REPO_ROOT / "packaging" / f"{APP_ID}.desktop").read_text(encoding="utf-8")
    assert f"Icon={APP_ID}" in desktop
    assert f"StartupWMClass={APP_ID}" in desktop
    assert "Terminal=false" in desktop

    master_png = REPO_ROOT / "branding/source/ctfd-dabadaba-scrawl-logo.png"
    assert master_png.is_file()
    image = QImage(str(master_png))
    assert not image.isNull()
    assert image.width() == 512 and image.height() == 512

    manifest = json.loads((REPO_ROOT / "branding/manifest.json").read_text(encoding="utf-8"))
    assert manifest["app_id"] == APP_ID
    assert manifest["source"]["sha256"] == hashlib.sha256(master_png.read_bytes()).hexdigest()
    expected_sizes = {16, 22, 24, 32, 48, 64, 128, 256, 512}
    found_sizes: set[int] = set()
    for asset in manifest["assets"]:
        asset_path = REPO_ROOT / asset["path"]
        assert asset_path.is_file()
        assert hashlib.sha256(asset_path.read_bytes()).hexdigest() == asset["sha256"]
        if asset["path"].endswith(".png"):
            icon = QImage(str(asset_path))
            assert not icon.isNull()
            assert icon.width() == icon.height()
            found_sizes.add(icon.width())
    assert found_sizes == expected_sizes

    scalable = f"branding/dist/linux/hicolor/scalable/apps/{APP_ID}.svg"
    artwork = manifest["artwork"]
    assert scalable in {asset["path"] for asset in manifest["assets"]}
    assert (REPO_ROOT / scalable).read_bytes() == (REPO_ROOT / artwork["path"]).read_bytes()
    assert hashlib.sha256((REPO_ROOT / scalable).read_bytes()).hexdigest() == artwork["sha256"]
