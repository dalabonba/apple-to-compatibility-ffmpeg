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
        'decimal', '_decimal', '_pydecimal', 'unicodedata', 'unittest', 'pydoc', 'tkinter',
        'multiprocessing', 'asyncio', 'concurrent', 'email', 'http', 'xml', 'tarfile',
    ],
    noarchive=False,
    optimize=2,
)

# 本程式只用到 QtCore / QtGui / QtWidgets，其餘 Qt 元件不打包以縮小體積
UNUSED_QT = re.compile(
    r'opengl32sw|d3dcompiler|libGLESv2|libEGL\.dll|libcrypto|libssl'
    r'|Qt5(Quick|Qml|QmlModels|Network|WebSockets|Svg|EglFS\w*)\b'
    r'|/translations/'
    r'|/plugins/(generic|iconengines|bearer|platforminputcontexts/\w*virtualkeyboard)'
    r'|/plugins/platforms/(lib)?q(webgl|vnc|linuxfb|eglfs|minimal|minimalegl)\.'
    r'|/plugins/imageformats/(?!(lib)?qico\.)',
    re.IGNORECASE)


def keep(entry):
    return not UNUSED_QT.search('/' + entry[0].replace(os.sep, '/'))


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
