# -*- mode: python ; coding: utf-8 -*-

import os
import re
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
    excludes=[
        'ssl', '_ssl', 'socket', '_socket', '_hashlib', 'bz2', '_bz2', 'lzma', '_lzma',
        'decimal', '_decimal', '_pydecimal', 'unicodedata', 'unittest', 'pydoc',
        'multiprocessing', 'asyncio', 'concurrent', 'email', 'http', 'xml', 'tarfile',
    ],
    noarchive=False,
    optimize=2,
)

# 用不到的 Tcl/Tk 資料：時區、示範程式、內建圖片與其他平台的拖放元件
DND_PLATFORM = 'win-x64' if sys.platform == 'win32' else 'linux-x64'
UNUSED = re.compile(
    r'/tzdata/|/demos/|/_tk_data/(images|msgs)/|/_tcl_data/msgs/|/tcl8/8\.\d/(tcltest|http)'
    rf'|/tkdnd/(?!{DND_PLATFORM}/)|\.lib$|libcrypto|libssl',
    re.IGNORECASE)


def keep(entry):
    return not UNUSED.search('/' + entry[0].replace(os.sep, '/'))


a.binaries = [entry for entry in a.binaries if keep(entry)]
a.datas = [entry for entry in a.datas if keep(entry)]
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
