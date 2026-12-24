# -*- mode: python ; coding: utf-8 -*-

import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(SPEC))
APP_SCRIPT = os.path.join(BASE_DIR, '..', 'apple_to_compatibility.py')
# 只有 Windows 能把圖示嵌進執行檔；Linux 的圖示由 .desktop 檔提供
ICON_PATH = os.path.join(BASE_DIR, 'img', 'icon.ico') if sys.platform == 'win32' else None

a = Analysis(
    [APP_SCRIPT],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='apple_to_compatibility',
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
    icon=ICON_PATH,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='apple_to_compatibility',
)
