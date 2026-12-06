# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path

project_root = Path(SPECPATH)

a = Analysis(
    [str(project_root / "main.py")],
    pathex=[str(project_root / "src")],
    binaries=[],
    datas=[
        (str(project_root / "models" / "pretrained" / "heuristic_distilled_v1.npz"), "models/pretrained"),
        (str(project_root / "assets" / "fonts" / "NotoSansArabic.ttf"), "assets/fonts"),
        (str(project_root / "assets" / "fonts" / "OFL-NotoSansArabic.txt"), "licenses"),
        (str(project_root / "THIRD_PARTY_NOTICES.md"), "licenses"),
        (str(project_root / "licenses" / "pygame-ce-LGPL.txt"), "licenses"),
        (str(project_root / "licenses" / "numpy-BSD.txt"), "licenses"),
        (str(project_root / "licenses" / "pyinstaller-COPYING.txt"), "licenses"),
    ],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest"],
    noarchive=False,
    optimize=1,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Backgammon",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
collect = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="Backgammon",
)
