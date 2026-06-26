#!/usr/bin/env python3
# -*- coding: utf-8 -*-


APP_STYLE = """
QMainWindow, QWidget {
    background: #202124;
    color: #f1f3f4;
    font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif;
    font-size: 12px;
}

QGroupBox {
    border: 1px solid #3c4043;
    border-radius: 6px;
    margin-top: 14px;
    padding: 10px 8px 8px 8px;
    color: #9aa0a6;
    font-weight: 600;
}

QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 10px;
    padding: 0 4px;
}

QLabel {
    color: #e8eaed;
}

QPushButton {
    background: #303134;
    border: 1px solid #5f6368;
    border-radius: 5px;
    color: #f1f3f4;
    padding: 6px 10px;
}

QPushButton:hover {
    background: #3c4043;
    border-color: #8ab4f8;
}

QPushButton:pressed {
    background: #174ea6;
}

QPushButton:disabled {
    color: #80868b;
    border-color: #3c4043;
}

QPushButton#primaryButton {
    background: #0f9d8a;
    border-color: #19b8a3;
    color: #061c18;
    font-weight: 600;
}

QPushButton#primaryButton:hover {
    background: #18b7a1;
}

QPushButton#dangerButton {
    background: #5f2120;
    border-color: #b3261e;
}

QComboBox, QSpinBox, QPlainTextEdit, QTextEdit {
    background: #111315;
    border: 1px solid #3c4043;
    border-radius: 5px;
    color: #f1f3f4;
    padding: 5px;
}

QComboBox:hover, QSpinBox:hover, QPlainTextEdit:focus, QTextEdit:focus {
    border-color: #8ab4f8;
}

QCheckBox {
    spacing: 6px;
}

QCheckBox::indicator {
    width: 14px;
    height: 14px;
}

QCheckBox::indicator:unchecked {
    background: #111315;
    border: 1px solid #5f6368;
    border-radius: 3px;
}

QCheckBox::indicator:checked {
    background: #0f9d8a;
    border: 1px solid #19b8a3;
    border-radius: 3px;
}

QTabWidget::pane {
    border: 1px solid #3c4043;
    border-radius: 6px;
}

QTabBar::tab {
    background: #282a2d;
    border: 1px solid #3c4043;
    color: #e8eaed;
    padding: 7px 12px;
    margin-right: 2px;
    border-top-left-radius: 5px;
    border-top-right-radius: 5px;
}

QTabBar::tab:selected {
    background: #111315;
    border-bottom-color: #111315;
    color: #8ab4f8;
}

QTableWidget {
    background: #111315;
    border: 1px solid #3c4043;
    border-radius: 5px;
    gridline-color: #3c4043;
    color: #f1f3f4;
}

QHeaderView::section {
    background: #282a2d;
    border: 1px solid #3c4043;
    color: #bdc1c6;
    padding: 5px;
}

QStatusBar {
    background: #202124;
    color: #bdc1c6;
}

QSplitter::handle {
    background: #303134;
}
"""
