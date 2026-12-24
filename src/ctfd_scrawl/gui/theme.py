"""Atelier Sophie W3C DTCG token loader and Qt 6 QPalette / QSS builder."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QGuiApplication, QPainter, QPaintEvent, QPalette, QPen
from PySide6.QtWidgets import QComboBox

_REF_RE = re.compile(r"^\{([^}]+)\}$")


class ThemePicker(QComboBox):
    """Keep the dropdown indicator visible on both native and styled Qt themes."""

    def paintEvent(self, event: QPaintEvent) -> None:
        super().paintEvent(event)
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            pen = QPen(self.palette().text().color(), 2)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            x = 15 if self.isRightToLeft() else self.width() - 15
            y = self.height() // 2
            painter.drawLine(x - 4, y - 2, x, y + 2)
            painter.drawLine(x, y + 2, x + 4, y - 2)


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
        border-radius: 24px;
    }}
    QLabel#StepLabel {{
        color: {tokens["inkMuted"]};
        padding: 0 8px;
        min-height: 40px;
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
        padding: 0;
    }}
    QLabel#AppTitle {{
        font-family: "{tokens["headingFont"]}", "Noto Serif", serif;
        font-size: 21px;
        font-weight: 700;
        color: {tokens["heading"]};
    }}
    QLabel#VersionPill {{
        background-color: {tokens["accentSoft"]};
        color: {tokens["onAccentSoft"]};
        border: 1px solid {tokens["rule"]};
        border-radius: 12px;
        padding: 4px 10px;
        font-family: "{tokens["monoFont"]}", "Noto Sans Mono", monospace;
        font-size: 11px;
        font-weight: 600;
    }}
    QFrame#Card {{
        background-color: {tokens["paperRaised"]};
        border: none;
        border-radius: 24px;
    }}
    QWidget#ExportFields, QScrollArea#FormScroll, QScrollArea#FormScroll > QWidget#qt_scrollarea_viewport {{
        background: transparent;
    }}
    QFrame#Progress {{
        background-color: {tokens["accentSoft"]};
        border-radius: 18px;
    }}
    QLabel#ProgressTitle {{
        color: {tokens["onAccentSoft"]};
        font-size: 17px;
        font-weight: 600;
    }}
    QLabel#DraftNote {{
        color: {tokens["onAccentSoft"]};
        font-size: 13px;
    }}
    QLabel#Ordinal {{
        min-width: 30px;
        min-height: 30px;
        border-radius: 15px;
        background-color: {tokens["accentSoft"]};
        color: {tokens["onAccentSoft"]};
        font-weight: bold;
    }}
    QFrame#Progress QPushButton#TextButton {{
        background: transparent;
        color: {tokens["onAccentSoft"]};
    }}
    QFrame#Progress QPushButton#TextButton:hover {{
        color: {tokens["onAccentSoft"]};
        background: {tokens["accentSoft"]};
        text-decoration: underline;
    }}
    QSplitter::handle {{
        width: 12px;
        background: transparent;
    }}
    QSplitter::handle:hover {{
        background: {tokens["accentSoft"]};
        border-radius: 6px;
    }}
    QLabel#SectionTitle {{
        font-family: "{tokens["headingFont"]}", "Noto Serif", serif;
        font-size: 21px;
        font-weight: 700;
        color: {tokens["heading"]};
    }}
    QLabel#MutedText {{
        color: {tokens["inkMuted"]};
        font-size: 13px;
    }}
    QLabel#MonoPreview, QPlainTextEdit#SetupReview {{
        font-family: "{tokens["monoFont"]}", "Noto Sans Mono", monospace;
        font-size: 12px;
        color: {tokens["inkMuted"]};
    }}
    QPlainTextEdit#SetupReview {{
        color: {tokens["ink"]};
        background: {tokens["paper"]};
        border: 2px solid transparent;
        border-radius: {tokens["buttonRadius"]};
        padding: 6px 8px;
    }}
    QPlainTextEdit#SetupReview:focus {{
        border-color: {tokens["accent"]};
    }}
    QLineEdit, QComboBox {{
        background-color: {tokens["paper"]};
        color: {tokens["ink"]};
        border: 1px solid {tokens["ruleStrong"]};
        border-radius: 12px;
        padding: 8px 12px;
        min-height: 22px;
    }}
    QLineEdit {{
        placeholder-text-color: {tokens["inkMuted"]};
    }}
    QComboBox QAbstractItemView {{
        color: {tokens["ink"]};
        background-color: {tokens["paperRaised"]};
        selection-background-color: {tokens["accentSoft"]};
        selection-color: {tokens["onAccentSoft"]};
        border: 1px solid {tokens["ruleStrong"]};
        padding: 4px;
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
    QPushButton, QRadioButton, QCheckBox {{
        min-height: 24px;
        border: 2px solid transparent;
        border-radius: 20px;
        padding: 6px 14px;
    }}
    QPushButton {{
        background-color: {tokens["accentSoft"]};
        color: {tokens["onAccentSoft"]};
        font-weight: 600;
    }}
    QPushButton#TextButton {{
        background: transparent;
        color: {tokens["accent"]};
        padding: 6px 10px;
    }}
    QPushButton#TextButton:hover {{
        background-color: {tokens["accentSoft"]};
        color: {tokens["onAccentSoft"]};
    }}
    QPushButton:checked, QPushButton:hover {{
        background-color: {tokens["accent"]};
        color: {tokens["onAccent"]};
    }}
    QRadioButton, QCheckBox {{
        background-color: {tokens["paperSunken"]};
        color: {tokens["ink"]};
        padding: 6px 12px;
        spacing: 8px;
    }}
    QRadioButton:checked, QCheckBox:checked {{
        background-color: {tokens["accentSoft"]};
        color: {tokens["onAccentSoft"]};
    }}
    QRadioButton:hover, QCheckBox:hover {{
        border-color: {tokens["ruleStrong"]};
    }}
    QRadioButton#ModeStart:!checked {{
        border-top-right-radius: 4px;
        border-bottom-right-radius: 4px;
    }}
    QRadioButton#ModeEnd:!checked {{
        border-top-left-radius: 4px;
        border-bottom-left-radius: 4px;
    }}
    QRadioButton::indicator {{
        width: 14px;
        height: 14px;
        border: 2px solid {tokens["inkMuted"]};
        border-radius: 9px;
    }}
    QRadioButton::indicator:checked {{
        background: {tokens["accent"]};
        border: 2px solid {tokens["onAccentSoft"]};
    }}
    QCheckBox::indicator {{
        width: 18px;
        height: 18px;
    }}
    QCheckBox::indicator:unchecked {{
        border: 2px solid {tokens["inkMuted"]};
        border-radius: 4px;
        width: 14px;
        height: 14px;
    }}
    QFrame#Progress QPushButton {{
        min-height: 32px;
        border-radius: 24px;
    }}
    QFrame#Progress QPushButton:enabled {{
        background-color: {tokens["paperRaised"]};
        color: {tokens["ink"]};
    }}
    QFrame#Progress QPushButton:enabled:hover {{
        background-color: {tokens["onAccentSoft"]};
        color: {tokens["accentSoft"]};
    }}
    QFrame#Progress QPushButton#PrimaryButton:enabled, QPushButton#PrimaryButton {{
        background-color: {tokens["accent"]};
        color: {tokens["onAccent"]};
    }}
    QFrame#Progress QPushButton#PrimaryButton:enabled:hover, QPushButton#PrimaryButton:hover {{
        background-color: {tokens["onAccentSoft"]};
        color: {tokens["accentSoft"]};
    }}
    QPushButton:pressed, QFrame#Progress QPushButton:pressed {{
        border-radius: {tokens["buttonRadius"]};
    }}
    QPushButton#PrimaryButton:disabled, QPushButton:disabled, QCheckBox:disabled, QRadioButton:disabled {{
        background-color: {tokens["paperSunken"]};
        color: {tokens["inkMuted"]};
        border-color: {tokens["rule"]};
    }}
    QPushButton:focus, QRadioButton:focus, QCheckBox:focus {{
        border-color: {tokens["accent"]};
    }}
    QPushButton#PrimaryButton:focus, QPushButton:focus:checked, QPushButton:focus:hover {{
        border-color: {tokens["ink"]};
    }}
    QTableWidget:focus, QPlainTextEdit#ActivityLog:focus, QTextEdit:focus {{
        border: 2px solid {tokens["accent"]};
    }}
    QProgressBar {{
        background-color: {tokens["paperSunken"]};
        border: 2px solid transparent;
        border-radius: {tokens["inputRadius"]};
        text-align: center;
        color: {tokens["ink"]};
        min-height: 6px;
        max-height: 6px;
        font-family: "{tokens["monoFont"]}", "Noto Sans Mono", monospace;
        font-size: 12px;
    }}
    QProgressBar::chunk {{
        background-color: {tokens["accent"]};
        border-radius: 3px;
    }}
    QTableWidget {{
        background-color: {tokens["paperRaised"]};
        alternate-background-color: {tokens["paperSunken"]};
        color: {tokens["ink"]};
        gridline-color: {tokens["rule"]};
        border: 2px solid transparent;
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
        padding: 7px 6px;
        font-weight: 600;
    }}
    QPlainTextEdit#ActivityLog {{
        placeholder-text-color: {tokens["inkMuted"]};
        background-color: {tokens["paperRaised"]};
        color: {tokens["ink"]};
        border: 2px solid transparent;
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
