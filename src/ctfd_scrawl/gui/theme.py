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
    roles = {key: _resolve_token(raw, entry) for key, entry in semantic.items()}
    for role, group, key in (
        ("inputRadius", "radius", "md"),
        ("buttonRadius", "radius", "lg"),
        ("compactGap", "spacing", "2"),
        ("gap", "spacing", "3"),
        ("gutter", "spacing", "4"),
    ):
        value = _resolve_token(raw, raw[group][key])
        if not re.fullmatch(r"[0-9]{1,2}px", value):
            raise ValueError(f"Invalid desktop dimension: {role}")
        roles[role] = value
    for family in ("body", "heading", "mono"):
        names = raw["typography"]["fontFamily"][family]["$value"]
        if not names or not re.fullmatch(r"[A-Za-z0-9 -]+", names[0]):
            raise ValueError(f"Invalid font family: {family}")
        roles[family + "Font"] = names[0]
    return roles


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
    QMainWindow, QWidget#CentralRoot, QDialog#SetupDialog {{
        background-color: {tokens["paper"]};
        color: {tokens["ink"]};
        font-family: "{tokens["bodyFont"]}", "Noto Sans", sans-serif;
        font-size: 13px;
    }}
    QFrame#HeaderBar {{
        background-color: {tokens["paper"]};
        border: none;
    }}
    QLabel, QPushButton, QRadioButton, QComboBox, QCheckBox, QLineEdit, QTableWidget {{
        font-family: "{tokens["bodyFont"]}", "Noto Sans", sans-serif;
        font-size: 14px;
    }}
    QFrame#StepRail {{
        background-color: {tokens["paperSunken"]};
        border-radius: 18px;
    }}
    QLabel#StepLabel {{
        color: {tokens["inkMuted"]};
        padding: 12px 16px;
        border-radius: 20px;
    }}
    QLabel#StepLabel[current="true"], QLabel#CountBadge {{
        background-color: {tokens["accentSoft"]};
        color: {tokens["onAccentSoft"]};
        font-weight: 600;
    }}
    QLabel#CountBadge {{
        padding: 3px 10px;
        border-radius: 12px;
    }}
    QLabel#FieldLabel {{
        color: {tokens["ink"]};
        font-size: 13px;
        font-weight: 600;
        padding-top: 6px;
    }}
    QLabel#AppTitle {{
        font-family: "{tokens["headingFont"]}", "Noto Serif", serif;
        font-size: 19px;
        font-weight: 700;
        color: {tokens["heading"]};
    }}
    QLabel#VersionPill {{
        background-color: {tokens["accentSoft"]};
        color: {tokens["onAccentSoft"]};
        border: 1px solid {tokens["rule"]};
        border-radius: 14px;
        padding: 2px 9px;
        font-family: "{tokens["monoFont"]}", "Noto Sans Mono", monospace;
        font-size: 11px;
        font-weight: 600;
    }}
    QFrame#Card {{
        background-color: {tokens["paperRaised"]};
        border: none;
        border-radius: 24px;
    }}
    QScrollArea#FormScroll, QScrollArea#FormScroll > QWidget#qt_scrollarea_viewport {{
        background: transparent;
    }}
    QFrame#Progress {{
        background-color: {tokens["accentSoft"]};
        border-radius: 24px;
    }}
    QLabel#ProgressTitle {{
        color: {tokens["onAccentSoft"]};
        font-size: 14px;
    }}
    QLabel#ProgressHeading {{
        color: {tokens["onAccentSoft"]};
        font-size: 20px;
        font-weight: 600;
    }}
    QSplitter::handle {{
        height: 12px;
        background: transparent;
    }}
    QLabel#SectionTitle {{
        font-family: "{tokens["headingFont"]}", "Noto Serif", serif;
        font-size: 19px;
        font-weight: 700;
        color: {tokens["heading"]};
    }}
    QLabel#MutedText {{
        color: {tokens["inkMuted"]};
        font-size: 12px;
    }}
    QLabel#MonoPreview {{
        font-family: "{tokens["monoFont"]}", "Noto Sans Mono", monospace;
        font-size: 12px;
        color: {tokens["inkMuted"]};
    }}
    QLineEdit, QComboBox {{
        background-color: {tokens["paper"]};
        color: {tokens["ink"]};
        border: 1px solid {tokens["ruleStrong"]};
        border-radius: 12px;
        padding: 8px 12px;
        min-height: 22px;
    }}
    QComboBox::drop-down {{
        width: 24px;
        border: none;
        background: transparent;
    }}
    QComboBox::down-arrow {{ width: 0px; height: 0px; }}
    QLineEdit:focus, QComboBox:focus {{
        border: 2px solid {tokens["accent"]};
        padding: 7px 11px;
    }}
    QPushButton {{
        background-color: {tokens["paperSunken"]};
        color: {tokens["ink"]};
        border: 1px solid {tokens["ruleStrong"]};
        border-radius: 18px;
        padding: 6px 14px;
        min-height: 22px;
        font-weight: 500;
    }}
    QPushButton#TextButton {{
        background: transparent;
        color: {tokens["accent"]};
        border-color: transparent;
    }}
    QPushButton#TextButton:focus {{
        border: 2px solid {tokens["accent"]};
    }}
    QPushButton#TextButton:hover, QPushButton:hover {{
        background-color: {tokens["accentSoft"]};
        color: {tokens["onAccentSoft"]};
    }}
    QPushButton:focus {{
        border: 2px solid {tokens["accent"]};
        padding: 5px 13px;
    }}
    QRadioButton, QCheckBox {{
        background-color: {tokens["paperSunken"]};
        color: {tokens["ink"]};
        border: 2px solid transparent;
        border-radius: {tokens["buttonRadius"]};
        min-height: 24px;
        padding: 4px 10px;
    }}
    QRadioButton:checked, QCheckBox:checked {{
        background-color: {tokens["accentSoft"]};
        color: {tokens["onAccentSoft"]};
        border-radius: 18px;
    }}
    QRadioButton:focus, QCheckBox:focus {{
        border-color: {tokens["accent"]};
    }}
    QRadioButton#ModeStart, QRadioButton#ModeEnd {{
        min-height: 30px;
        padding: 6px 10px;
    }}
    QRadioButton#ModeStart:!checked {{
        border-top-right-radius: 4px;
        border-bottom-right-radius: 4px;
    }}
    QRadioButton#ModeEnd:!checked {{
        border-top-left-radius: 4px;
        border-bottom-left-radius: 4px;
    }}
    QRadioButton::indicator, QCheckBox::indicator {{
        width: 14px;
        height: 14px;
        border: 2px solid {tokens["inkMuted"]};
        border-radius: 5px;
    }}
    QRadioButton::indicator {{ border-radius: 9px; }}
    QRadioButton::indicator:checked, QCheckBox::indicator:checked {{
        background: {tokens["accent"]};
        border: 2px solid {tokens["onAccentSoft"]};
    }}
    QPushButton#PrimaryButton {{
        border-radius: 18px;
        background-color: {tokens["accent"]};
        color: {tokens["onAccent"]};
        border: 1px solid {tokens["accent"]};
        font-weight: 600;
    }}
    QPushButton#PrimaryButton[launch="true"] {{ min-height: 34px; border-radius: 24px; }}
    QPushButton#PrimaryButton:hover {{
        background-color: {tokens["onAccentSoft"]};
        color: {tokens["accentSoft"]};
    }}
    QPushButton#PrimaryButton:pressed {{ border-radius: 12px; }}
    QPushButton#PrimaryButton:focus {{
        border: 2px solid {tokens["onAccent"]};
        padding: 5px 13px;
    }}
    QPushButton#PrimaryButton:disabled, QPushButton:disabled {{
        background-color: {tokens["paperSunken"]};
        color: {tokens["inkMuted"]};
        border: 1px solid {tokens["rule"]};
    }}
    QTableWidget:focus, QPlainTextEdit:focus, QTextEdit:focus {{
        border: 2px solid {tokens["accent"]};
    }}
    QProgressBar {{
        background-color: {tokens["paperSunken"]};
        border: 1px solid {tokens["rule"]};
        border-radius: {tokens["inputRadius"]};
        text-align: center;
        color: {tokens["ink"]};
        min-height: 10px;
        max-height: 10px;
        font-family: "{tokens["monoFont"]}", "Noto Sans Mono", monospace;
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
        border-radius: {tokens["inputRadius"]};
        selection-background-color: {tokens["accentSoft"]};
        selection-color: {tokens["onAccentSoft"]};
    }}
    QHeaderView::section {{
        background-color: {tokens["paperSunken"]};
        color: {tokens["ink"]};
        border: none;
        border-bottom: 1px solid {tokens["rule"]};
        border-right: none;
        padding: 9px 10px;
        font-weight: 600;
    }}
    QPlainTextEdit#ActivityLog {{
        background-color: {tokens["paperSunken"]};
        color: {tokens["ink"]};
        border: 1px solid {tokens["rule"]};
        border-radius: {tokens["inputRadius"]};
        font-family: "{tokens["monoFont"]}", "Noto Sans Mono", monospace;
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
