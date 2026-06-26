# -*- mode: python ; coding: utf-8 -*-

from pathlib import Path


a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=['serial.tools.list_ports_windows', 'serial.tools.list_ports_common'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=['pyinstaller_hooks\\pyqt6_dll_path.py'],
    excludes=[],
    noarchive=False,
    optimize=0,
)

# PyQt6 6.11 wheels use the Windows ICU runtime. PyInstaller may collect
# incompatible Anaconda ICU DLLs from the base environment, which breaks
# importing QtCore/QtWidgets at runtime with "找不到指定的程序".
a.binaries = [
    binary
    for binary in a.binaries
    if Path(binary[0]).name.lower() not in {"icuuc.dll", "icudt73.dll"}
]

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='传感器数据读取',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='传感器数据读取',
)
