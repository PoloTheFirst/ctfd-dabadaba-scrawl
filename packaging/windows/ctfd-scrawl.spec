# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller --onedir specification shared by Windows installers and Linux nFPM staging."""

import os
from pathlib import Path

SPEC_DIR = Path(SPECPATH).resolve()
REPO_ROOT = SPEC_DIR.parents[1]
GENERATED = SPEC_DIR / "generated"

datas = [
    (str(REPO_ROOT / "design" / "tokens.json"), "ctfd_scrawl/assets"),
    (str(REPO_ROOT / "branding" / "source" / "ctfd-dabadaba-scrawl-logo.png"), "ctfd_scrawl/assets"),
]

is_windows = os.name == "nt"
ico_path = GENERATED / "ctfd-dabadaba-scrawl.ico"
ver_file = GENERATED / "version_info.txt"

a = Analysis(
    [str(REPO_ROOT / "src" / "ctfd_scrawl" / "__main__.py")],
    pathex=[str(REPO_ROOT / "src")],
    binaries=[],
    datas=datas,
    hiddenimports=[
        "keyring.backends",
        "keyring.backends.SecretService",
        "keyring.backends.Windows",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "unittest", "pydoc"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ctfd-dabadaba-scrawl",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    icon=str(ico_path) if is_windows and ico_path.is_file() else None,
    version=str(ver_file) if is_windows and ver_file.is_file() else None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="ctfd-dabadaba-scrawl",
)
