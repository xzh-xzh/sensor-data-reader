#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Ensure PyQt6 Qt DLLs are discoverable in PyInstaller one-file builds."""

import os
import sys


if not hasattr(sys, "_sensor_reader_qt_dll_handles"):
    sys._sensor_reader_qt_dll_handles = []


def _prepend_path(path):
    if not path or not os.path.isdir(path):
        return

    existing = os.environ.get("PATH", "")
    parts = existing.split(os.pathsep) if existing else []
    if path not in parts:
        os.environ["PATH"] = path + os.pathsep + existing

    if hasattr(os, "add_dll_directory"):
        try:
            sys._sensor_reader_qt_dll_handles.append(os.add_dll_directory(path))
        except OSError:
            pass


if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
    _prepend_path(os.path.join(sys._MEIPASS, "PyQt6", "Qt6", "bin"))
    _prepend_path(sys._MEIPASS)
