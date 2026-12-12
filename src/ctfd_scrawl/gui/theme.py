"""Atelier Sophie W3C DTCG token loader and Qt 6 QPalette / QSS builder."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QGuiApplication, QPalette

_REF_RE = re.compile(r"^\{([^}]+)\}$")


def locate_repo_asset(relative_path: str) -> Path | None:
    """Locate an asset from checkout, wheel, PyInstaller bundle, or FHS data directory."""
    here = Path(__file__).resolve()
    asset_name = Path(relative_path).name
    candidates: list[Path] = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        mp = Path(str(meipass))
        candidates.extend(
            [
                mp / relative_path,
                mp / "ctfd_scrawl" / "assets" / asset_name,
            ]
        )
    candidates.extend(
        [
            here.parents[3] / relative_path,
            here.parents[1] / "assets" / asset_name,
            Path("/usr/share/ctfd-dabadaba-scrawl") / relative_path,
            Path("/usr/share/ctfd-dabadaba-scrawl/assets") / asset_name,
            Path.cwd() / relative_path,
        ]
    )
    for path in candidates:
        if path.is_file():
            return path
    return None


def _lookup_path(root: dict[str, Any], dotted: str) -> Any:
    node: Any = root
    for part in dotted.split("."):
        node = node[part]
    return node


def _resolve_token(root: dict[str, Any], value: Any, depth: int = 0) -> str:
    if depth > 8:
        raise ValueError("Circular DTCG token reference detected.")
    if isinstance(value, dict) and "$value" in value:
        return _resolve_token(root, value["$value"], depth + 1)
    if isinstance(value, str):
        match = _REF_RE.fullmatch(value.strip())
        if match:
            target = _lookup_path(root, match.group(1))
            return _resolve_token(root, target, depth + 1)
        return value
    raise ValueError(f"Unsupported DTCG token value: {value!r}")


def load_theme_tokens(theme_name: str, tokens_path: Path | None = None) -> dict[str, str]:
    """Load semantic Sophie palette tokens ('parchment' or 'mahogany') from design/tokens.json."""
    resolved_path = tokens_path or locate_repo_asset("design/tokens.json")
    if resolved_path is None:
        raise FileNotFoundError("Could not locate design/tokens.json")
    raw = json.loads(resolved_path.read_text(encoding="utf-8"))
    variant = "mahogany" if theme_name.lower() == "mahogany" else "parchment"
    semantic = raw["color"]["semantic"][variant]
    return {key: _resolve_token(raw, entry) for key, entry in semantic.items()}


def resolve_effective_theme(preference: str) -> str:
    """Resolve 'system' | 'parchment' | 'mahogany' to 'parchment' or 'mahogany'."""
    pref = preference.strip().lower()
    if pref in ("parchment", "mahogany"):
        return pref
    app = QGuiApplication.instance()
    if isinstance(app, QGuiApplication):
        hints = app.styleHints()
        if hints is not None and hints.colorScheme() == Qt.ColorScheme.Dark:
            return "mahogany"
    return "parchment"


def build_qpalette(tokens: dict[str, str]) -> QPalette:
    """Construct a Qt QPalette strictly from resolved Sophie semantic tokens."""
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(tokens["paper"]))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(tokens["ink"]))
    palette.setColor(QPalette.ColorRole.Base, QColor(tokens["paperRaised"]))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor(tokens["paperSunken"]))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(tokens["paperRaised"]))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor(tokens["ink"]))
    palette.setColor(QPalette.ColorRole.Text, QColor(tokens["ink"]))
    palette.setColor(QPalette.ColorRole.PlaceholderText, QColor(tokens["inkMuted"]))
    palette.setColor(QPalette.ColorRole.Button, QColor(tokens["paperSunken"]))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(tokens["ink"]))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(tokens["accent"]))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor(tokens["onAccent"]))
    palette.setColor(QPalette.ColorRole.Link, QColor(tokens["accent"]))
    return palette


def build_stylesheet(tokens: dict[str, str]) -> str:
    """Construct Qt QSS strictly from resolved Atelier Sophie semantic tokens."""
    return f"""
    QMainWindow, QWidget#CentralRoot {{
        background-color: {tokens["paper"]};
        color: {tokens["ink"]};
        font-family: "Outfit", "Noto Sans", sans-serif;
        font-size: 13px;
    }}
    QFrame#HeaderBar {{
        background-color: {tokens["paperRaised"]};
        border-bottom: 1px solid {tokens["rule"]};
    }}
    QLabel#AppTitle {{
        font-family: "Georgia", "Noto Serif", serif;
        font-size: 19px;
        font-weight: 700;
        color: {tokens["heading"]};
    }}
    QLabel#VersionPill {{
        background-color: {tokens["accentSoft"]};
        color: {tokens["onAccentSoft"]};
        border: 1px solid {tokens["rule"]};
        border-radius: 9px;
        padding: 2px 9px;
        font-family: "JetBrains Mono", "Noto Sans Mono", monospace;
        font-size: 11px;
        font-weight: 600;
    }}
    QFrame#Card {{
        background-color: {tokens["paperRaised"]};
        border: 1px solid {tokens["rule"]};
        border-radius: 10px;
    }}
    QLabel#SectionTitle {{
        font-family: "Georgia", "Noto Serif", serif;
        font-size: 14px;
        font-weight: 700;
        color: {tokens["heading"]};
    }}
    QLabel#MutedText {{
        color: {tokens["inkMuted"]};
        font-size: 12px;
    }}
    QLabel#MonoPreview {{
        font-family: "JetBrains Mono", "Noto Sans Mono", monospace;
        font-size: 12px;
        color: {tokens["inkMuted"]};
    }}
    QLineEdit, QComboBox {{
        background-color: {tokens["paper"]};
        color: {tokens["ink"]};
        border: 1px solid {tokens["ruleStrong"]};
        border-radius: 6px;
        padding: 6px 10px;
        min-height: 22px;
    }}
    QLineEdit:focus, QComboBox:focus {{
        border: 2px solid {tokens["accent"]};
        padding: 5px 9px;
    }}
    QPushButton {{
        background-color: {tokens["paperSunken"]};
        color: {tokens["ink"]};
        border: 1px solid {tokens["ruleStrong"]};
        border-radius: 6px;
        padding: 6px 14px;
        min-height: 22px;
        font-weight: 500;
    }}
    QPushButton:hover {{
        background-color: {tokens["accentSoft"]};
        color: {tokens["onAccentSoft"]};
    }}
    QPushButton:focus {{
        border: 2px solid {tokens["accent"]};
    }}
    QPushButton#PrimaryButton {{
        background-color: {tokens["accent"]};
        color: {tokens["onAccent"]};
        border: 1px solid {tokens["accent"]};
        font-weight: 600;
    }}
    QPushButton#PrimaryButton:disabled, QPushButton:disabled {{
        background-color: {tokens["paperSunken"]};
        color: {tokens["inkMuted"]};
        border: 1px solid {tokens["rule"]};
    }}
    QProgressBar {{
        background-color: {tokens["paperSunken"]};
        border: 1px solid {tokens["rule"]};
        border-radius: 6px;
        text-align: center;
        color: {tokens["ink"]};
        min-height: 20px;
        font-family: "JetBrains Mono", "Noto Sans Mono", monospace;
        font-size: 12px;
    }}
    QProgressBar::chunk {{
        background-color: {tokens["accent"]};
        border-radius: 5px;
    }}
    QTableWidget {{
        background-color: {tokens["paperRaised"]};
        alternate-background-color: {tokens["paperSunken"]};
        color: {tokens["ink"]};
        gridline-color: {tokens["rule"]};
        border: 1px solid {tokens["rule"]};
        border-radius: 6px;
        selection-background-color: {tokens["accentSoft"]};
        selection-color: {tokens["onAccentSoft"]};
    }}
    QHeaderView::section {{
        background-color: {tokens["paperSunken"]};
        color: {tokens["ink"]};
        border: none;
        border-bottom: 1px solid {tokens["rule"]};
        border-right: 1px solid {tokens["rule"]};
        padding: 6px 8px;
        font-weight: 600;
    }}
    QPlainTextEdit#ActivityLog {{
        background-color: {tokens["paperSunken"]};
        color: {tokens["ink"]};
        border: 1px solid {tokens["rule"]};
        border-radius: 6px;
        font-family: "JetBrains Mono", "Noto Sans Mono", monospace;
        font-size: 12px;
        padding: 6px;
    }}
    QFrame#StatusBanner[severity="info"] {{
        background-color: {tokens["infoBg"]};
        border: 1px solid {tokens["info"]};
        border-radius: 8px;
    }}
    QFrame#StatusBanner[severity="info"] QLabel {{
        color: {tokens["info"]};
    }}
    QFrame#StatusBanner[severity="ok"] {{
        background-color: {tokens["okBg"]};
        border: 1px solid {tokens["ok"]};
        border-radius: 8px;
    }}
    QFrame#StatusBanner[severity="ok"] QLabel {{
        color: {tokens["ok"]};
    }}
    QFrame#StatusBanner[severity="warn"] {{
        background-color: {tokens["warnBg"]};
        border: 1px solid {tokens["warn"]};
        border-radius: 8px;
    }}
    QFrame#StatusBanner[severity="warn"] QLabel {{
        color: {tokens["warn"]};
    }}
    QFrame#StatusBanner[severity="crit"] {{
        background-color: {tokens["critBg"]};
        border: 1px solid {tokens["crit"]};
        border-radius: 8px;
    }}
    QFrame#StatusBanner[severity="crit"] QLabel {{
        color: {tokens["crit"]};
    }}
    """
