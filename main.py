#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
import os
from pathlib import Path


def configure_qt_dll_paths():
    if not getattr(sys, "frozen", False):
        return

    debug_boot = os.environ.get("SENSOR_READER_DEBUG_BOOT") == "1"
    base_dir = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
    candidates = [
        base_dir / "PyQt6" / "Qt6" / "bin",
        Path(sys.executable).resolve().parent / "_internal" / "PyQt6" / "Qt6" / "bin",
        Path(sys.executable).resolve().parent / "PyQt6" / "Qt6" / "bin",
    ]

    if debug_boot:
        print(f"frozen={getattr(sys, 'frozen', False)}")
        print(f"executable={sys.executable}")
        print(f"_MEIPASS={getattr(sys, '_MEIPASS', None)}")

    handles = []
    for path in candidates:
        if debug_boot:
            print(f"qt dll candidate: {path} exists={path.is_dir()}")
        if not path.is_dir():
            continue
        os.environ["PATH"] = str(path) + os.pathsep + os.environ.get("PATH", "")
        if hasattr(os, "add_dll_directory"):
            handles.append(os.add_dll_directory(str(path)))

    sys._sensor_reader_qt_dll_handles = handles


configure_qt_dll_paths()

if os.environ.get("SENSOR_READER_DEBUG_BOOT") == "1":
    print("import PyQt6.QtCore ...")
from PyQt6 import QtCore
if os.environ.get("SENSOR_READER_DEBUG_BOOT") == "1":
    print("QtCore ok")
    print("import PyQt6.QtGui ...")
from PyQt6 import QtGui
if os.environ.get("SENSOR_READER_DEBUG_BOOT") == "1":
    print("QtGui ok")
    print("import PyQt6.QtWidgets ...")
from PyQt6.QtWidgets import QApplication
if os.environ.get("SENSOR_READER_DEBUG_BOOT") == "1":
    print("QtWidgets ok")

from sensor_reader.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("传感器数据读取")
    app.setOrganizationName("Codex")

    window = MainWindow()
    window.resize(1280, 820)
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
