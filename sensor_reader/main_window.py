#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Dict

from PyQt6.QtCore import Qt, QTimer, pyqtSlot
from PyQt6.QtGui import QTextCursor
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMainWindow,
    QPlainTextEdit,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QSplitter,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .data_recorder import DataRecorder
from .plot_widget import RealtimePlotWidget
from .sensor_data import SensorDataStore, SensorSample
from .serial_controller import SerialController
from .style import APP_STYLE


class MainWindow(QMainWindow):
    COLORS = [
        (66, 133, 244),
        (15, 157, 88),
        (251, 188, 5),
        (234, 67, 53),
        (0, 188, 212),
        (255, 112, 67),
        (171, 71, 188),
        (124, 179, 66),
    ]

    def __init__(self):
        super().__init__()

        self.app_dir = Path(__file__).resolve().parents[1]
        self.data_dir = self.app_dir / "data"
        self.data_dir.mkdir(parents=True, exist_ok=True)

        self.serial = SerialController()
        self.store = SensorDataStore(max_points=500)
        self.recorder = DataRecorder()

        self.received_bytes = 0
        self.received_lines = 0
        self.parsed_samples = 0
        self.sensor_counts = defaultdict(int)
        self.sensor_rows: Dict[int, int] = {}
        self.sensor_colors: Dict[int, tuple] = {}
        self._line_prefix_required = True

        self.setWindowTitle("传感器数据读取")
        self.setStyleSheet(APP_STYLE)

        self.setup_ui()
        self.connect_signals()
        self.refresh_ports()
        self.update_counters()

        self.plot_timer = QTimer(self)
        self.plot_timer.timeout.connect(self.update_plots)
        self.plot_timer.start(100)

    def setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(10, 10, 10, 8)
        root.setSpacing(8)

        header = QHBoxLayout()
        title = QLabel("传感器数据读取")
        title.setStyleSheet("font-size: 20px; font-weight: 700; color: #e8eaed;")
        header.addWidget(title)
        header.addStretch()
        self.connection_state_label = QLabel("● 未连接")
        self.connection_state_label.setStyleSheet("color: #9aa0a6; font-weight: 600;")
        header.addWidget(self.connection_state_label)
        root.addLayout(header)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(self.create_left_panel())
        splitter.addWidget(self.create_right_panel())
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([330, 950])
        root.addWidget(splitter, 1)

        self.statusBar().showMessage("就绪")

    def create_left_panel(self) -> QWidget:
        panel = QWidget()
        panel.setMinimumWidth(300)
        panel.setMaximumWidth(380)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        layout.addWidget(self.create_serial_group())
        layout.addWidget(self.create_receive_group())
        layout.addWidget(self.create_save_group())
        layout.addWidget(self.create_quick_command_group())
        layout.addStretch()

        return panel

    def create_serial_group(self) -> QGroupBox:
        group = QGroupBox("串口设置")
        grid = QGridLayout(group)
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(8)

        self.port_combo = QComboBox()
        self.refresh_btn = QPushButton("刷新")
        self.baud_combo = QComboBox()
        self.baud_combo.addItems(
            ["1200", "2400", "4800", "9600", "19200", "38400", "57600", "115200", "230400", "460800", "500000", "921600", "1000000"]
        )
        self.baud_combo.setCurrentText("115200")

        self.data_bits_combo = QComboBox()
        self.data_bits_combo.addItems(["5", "6", "7", "8"])
        self.data_bits_combo.setCurrentText("8")

        self.parity_combo = QComboBox()
        for label, value in [("None", "N"), ("Even", "E"), ("Odd", "O"), ("Mark", "M"), ("Space", "S")]:
            self.parity_combo.addItem(label, value)

        self.stop_bits_combo = QComboBox()
        for label, value in [("1", 1.0), ("1.5", 1.5), ("2", 2.0)]:
            self.stop_bits_combo.addItem(label, value)

        self.connect_btn = QPushButton("连接")
        self.connect_btn.setObjectName("primaryButton")

        grid.addWidget(QLabel("端口"), 0, 0)
        grid.addWidget(self.port_combo, 0, 1)
        grid.addWidget(self.refresh_btn, 0, 2)
        grid.addWidget(QLabel("波特率"), 1, 0)
        grid.addWidget(self.baud_combo, 1, 1, 1, 2)
        grid.addWidget(QLabel("数据位"), 2, 0)
        grid.addWidget(self.data_bits_combo, 2, 1, 1, 2)
        grid.addWidget(QLabel("校验"), 3, 0)
        grid.addWidget(self.parity_combo, 3, 1, 1, 2)
        grid.addWidget(QLabel("停止位"), 4, 0)
        grid.addWidget(self.stop_bits_combo, 4, 1, 1, 2)
        grid.addWidget(self.connect_btn, 5, 0, 1, 3)

        return group

    def create_receive_group(self) -> QGroupBox:
        group = QGroupBox("接收显示")
        layout = QGridLayout(group)
        layout.setHorizontalSpacing(8)
        layout.setVerticalSpacing(8)

        self.hex_display_check = QCheckBox("HEX 显示")
        self.timestamp_check = QCheckBox("时间戳")
        self.autoscroll_check = QCheckBox("自动滚动")
        self.autoscroll_check.setChecked(True)
        self.parse_sensor_check = QCheckBox("解析传感器")
        self.parse_sensor_check.setChecked(True)

        self.max_lines_spin = QSpinBox()
        self.max_lines_spin.setRange(200, 20000)
        self.max_lines_spin.setSingleStep(200)
        self.max_lines_spin.setValue(3000)

        self.display_points_spin = QSpinBox()
        self.display_points_spin.setRange(50, 5000)
        self.display_points_spin.setSingleStep(50)
        self.display_points_spin.setValue(500)

        self.clear_receive_btn = QPushButton("清空接收区")
        self.clear_all_btn = QPushButton("清空全部数据")

        layout.addWidget(self.hex_display_check, 0, 0)
        layout.addWidget(self.timestamp_check, 0, 1)
        layout.addWidget(self.autoscroll_check, 1, 0)
        layout.addWidget(self.parse_sensor_check, 1, 1)
        layout.addWidget(QLabel("接收区行数"), 2, 0)
        layout.addWidget(self.max_lines_spin, 2, 1)
        layout.addWidget(QLabel("曲线点数"), 3, 0)
        layout.addWidget(self.display_points_spin, 3, 1)
        layout.addWidget(self.clear_receive_btn, 4, 0)
        layout.addWidget(self.clear_all_btn, 4, 1)

        return group

    def create_save_group(self) -> QGroupBox:
        group = QGroupBox("数据保存")
        layout = QVBoxLayout(group)
        layout.setSpacing(8)

        dir_row = QHBoxLayout()
        self.data_dir_label = QLabel(str(self.data_dir))
        self.data_dir_label.setWordWrap(True)
        self.choose_dir_btn = QPushButton("选择目录")
        dir_row.addWidget(self.data_dir_label, 1)
        dir_row.addWidget(self.choose_dir_btn)
        layout.addLayout(dir_row)

        button_row = QGridLayout()
        self.record_btn = QPushButton("开始记录")
        self.record_btn.setCheckable(True)
        self.record_btn.setObjectName("primaryButton")
        self.save_receive_btn = QPushButton("保存接收区")
        self.save_parsed_btn = QPushButton("保存解析 CSV")

        button_row.addWidget(self.record_btn, 0, 0, 1, 2)
        button_row.addWidget(self.save_receive_btn, 1, 0)
        button_row.addWidget(self.save_parsed_btn, 1, 1)
        layout.addLayout(button_row)

        return group

    def create_quick_command_group(self) -> QGroupBox:
        group = QGroupBox("快捷命令")
        grid = QGridLayout(group)
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(8)

        commands = [
            ("SCAN", "ML SCAN\r\n"),
            ("START", "ML START\r\n"),
            ("STOP", "ML STOP\r\n"),
            ("CALIB", "ML CALIB\r\n"),
            ("FLAG", "ML FLAG\r\n"),
        ]
        for index, (label, command) in enumerate(commands):
            btn = QPushButton(label)
            btn.clicked.connect(lambda _=False, cmd=command: self.send_quick_command(cmd))
            grid.addWidget(btn, index // 2, index % 2)

        return group

    def create_right_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        self.counter_label = QLabel()
        self.counter_label.setStyleSheet("color: #bdc1c6;")
        layout.addWidget(self.counter_label)

        self.tabs = QTabWidget()
        self.tabs.addTab(self.create_receive_tab(), "数据监视")
        self.tabs.addTab(self.create_sensor_tab(), "传感器曲线")
        layout.addWidget(self.tabs, 1)

        layout.addWidget(self.create_send_group())
        return panel

    def create_receive_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(8, 8, 8, 8)
        self.receive_text = QPlainTextEdit()
        self.receive_text.setReadOnly(True)
        self.receive_text.document().setMaximumBlockCount(self.max_lines_spin.value())
        self.receive_text.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout.addWidget(self.receive_text)
        return tab

    def create_sensor_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        self.sensor_table = QTableWidget(0, 6)
        self.sensor_table.setHorizontalHeaderLabels(["传感器", "X", "Y", "Z", "数量", "更新时间"])
        self.sensor_table.verticalHeader().setVisible(False)
        self.sensor_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.sensor_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.sensor_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.sensor_table.setMaximumHeight(190)
        layout.addWidget(self.sensor_table)

        self.plot_widgets: Dict[str, RealtimePlotWidget] = {}
        for axis, title, color in [
            ("x", "X 轴", "#8ab4f8"),
            ("y", "Y 轴", "#34a853"),
            ("z", "Z 轴", "#fbbc04"),
        ]:
            plot = RealtimePlotWidget(f"{title}实时曲线", title, color)
            self.plot_widgets[axis] = plot
            layout.addWidget(plot, 1)

        return tab

    def create_send_group(self) -> QGroupBox:
        group = QGroupBox("发送")
        layout = QHBoxLayout(group)
        layout.setSpacing(8)

        self.send_input = QPlainTextEdit()
        self.send_input.setPlaceholderText("输入要发送的数据")
        self.send_input.setMaximumHeight(76)
        layout.addWidget(self.send_input, 1)

        option_column = QVBoxLayout()
        self.send_hex_check = QCheckBox("HEX")
        self.append_newline_check = QCheckBox("自动换行")
        self.append_newline_check.setChecked(True)
        self.send_btn = QPushButton("发送")
        self.send_btn.setObjectName("primaryButton")
        option_column.addWidget(self.send_hex_check)
        option_column.addWidget(self.append_newline_check)
        option_column.addWidget(self.send_btn)
        layout.addLayout(option_column)

        return group

    def connect_signals(self):
        self.refresh_btn.clicked.connect(self.refresh_ports)
        self.connect_btn.clicked.connect(self.toggle_connection)
        self.clear_receive_btn.clicked.connect(self.clear_receive)
        self.clear_all_btn.clicked.connect(self.clear_all_data)
        self.choose_dir_btn.clicked.connect(self.choose_data_dir)
        self.record_btn.toggled.connect(self.toggle_recording)
        self.save_receive_btn.clicked.connect(self.save_receive_text)
        self.save_parsed_btn.clicked.connect(self.save_parsed_csv)
        self.send_btn.clicked.connect(self.send_from_ui)
        self.max_lines_spin.valueChanged.connect(self.on_max_lines_changed)
        self.display_points_spin.valueChanged.connect(self.on_display_points_changed)

        self.serial.connected_changed.connect(self.on_connection_changed)
        self.serial.raw_received.connect(self.on_raw_received)
        self.serial.line_received.connect(self.on_line_received)
        self.serial.error.connect(self.on_error)
        self.serial.status.connect(self.append_status)

    def refresh_ports(self):
        current = self.port_combo.currentData()
        self.port_combo.clear()

        ports = self.serial.available_ports()
        for port in ports:
            description = port.description or ""
            text = f"{port.device} - {description}" if description else port.device
            self.port_combo.addItem(text, port.device)

        if current:
            for index in range(self.port_combo.count()):
                if self.port_combo.itemData(index) == current:
                    self.port_combo.setCurrentIndex(index)
                    break

        if not ports:
            self.append_status("未发现可用串口")

    def toggle_connection(self):
        if self.serial.is_connected():
            self.serial.disconnect()
            return

        port = self.port_combo.currentData()
        if not port:
            self.on_error("请选择串口")
            return

        self.serial.connect_port(
            port=port,
            baudrate=int(self.baud_combo.currentText()),
            data_bits=int(self.data_bits_combo.currentText()),
            parity=self.parity_combo.currentData(),
            stop_bits=float(self.stop_bits_combo.currentData()),
        )

    @pyqtSlot(bool)
    def on_connection_changed(self, connected: bool):
        self.connect_btn.setText("断开" if connected else "连接")
        self.connect_btn.setObjectName("dangerButton" if connected else "primaryButton")
        self.connect_btn.style().unpolish(self.connect_btn)
        self.connect_btn.style().polish(self.connect_btn)

        for widget in [self.port_combo, self.refresh_btn, self.baud_combo, self.data_bits_combo, self.parity_combo, self.stop_bits_combo]:
            widget.setEnabled(not connected)

        if connected:
            info = self.serial.connection_info()
            text = f"● 已连接 {info.get('port', '')}"
            self.connection_state_label.setText(text)
            self.connection_state_label.setStyleSheet("color: #34a853; font-weight: 700;")
            self.statusBar().showMessage(f"已连接 {info.get('port')} @ {info.get('baudrate')}bps")
        else:
            self.connection_state_label.setText("● 未连接")
            self.connection_state_label.setStyleSheet("color: #9aa0a6; font-weight: 600;")
            self.statusBar().showMessage("未连接")

    @pyqtSlot(bytes)
    def on_raw_received(self, data: bytes):
        self.received_bytes += len(data)
        self.recorder.record_raw(data, hex_mode=self.hex_display_check.isChecked())
        self.append_received_bytes(data)
        self.update_counters()

    @pyqtSlot(str)
    def on_line_received(self, line: str):
        self.received_lines += 1

        if self.parse_sensor_check.isChecked():
            sample = self.store.parse_line(line)
            if sample is not None:
                self.parsed_samples += 1
                self.sensor_counts[sample.sensor_id] += 1
                self.recorder.record_sample(sample)
                self.ensure_sensor_curve(sample.sensor_id)
                self.update_sensor_table(sample)

        self.update_counters()

    @pyqtSlot(str)
    def on_error(self, message: str):
        self.append_status(f"错误: {message}")
        self.statusBar().showMessage(message)

    def append_received_bytes(self, data: bytes):
        cursor = self.receive_text.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        self.receive_text.setTextCursor(cursor)

        if self.hex_display_check.isChecked():
            text = " ".join(f"{byte:02X}" for byte in data)
            if self.timestamp_check.isChecked():
                text = f"{self.current_timestamp()} {text}"
            self.receive_text.appendPlainText(text)
            self._line_prefix_required = True
        else:
            text = data.decode("utf-8", errors="replace")
            if self.timestamp_check.isChecked():
                self.insert_text_with_timestamps(text)
            else:
                self.receive_text.insertPlainText(text)

        if self.autoscroll_check.isChecked():
            self.receive_text.verticalScrollBar().setValue(self.receive_text.verticalScrollBar().maximum())

    def insert_text_with_timestamps(self, text: str):
        for segment in text.splitlines(keepends=True):
            if self._line_prefix_required:
                self.receive_text.insertPlainText(f"{self.current_timestamp()} ")
                self._line_prefix_required = False
            self.receive_text.insertPlainText(segment)
            if segment.endswith("\n") or segment.endswith("\r"):
                self._line_prefix_required = True

    def append_status(self, message: str):
        self.receive_text.appendPlainText(f">>> {message}")
        self._line_prefix_required = True
        if self.autoscroll_check.isChecked():
            self.receive_text.verticalScrollBar().setValue(self.receive_text.verticalScrollBar().maximum())

    def send_from_ui(self):
        payload = self.send_input.toPlainText()
        if not payload.strip():
            self.on_error("发送内容为空")
            return

        hex_mode = self.send_hex_check.isChecked()
        if not hex_mode and self.append_newline_check.isChecked() and not payload.endswith(("\r", "\n")):
            payload += "\r\n"

        if self.serial.send(payload, hex_mode=hex_mode):
            mode = "HEX" if hex_mode else "TEXT"
            self.append_status(f"已发送 {len(payload)} 字符 ({mode})")
            self.send_input.clear()

    def send_quick_command(self, command: str):
        if self.serial.send(command, hex_mode=False):
            self.append_status(f"已发送: {command.strip()}")

    def choose_data_dir(self):
        selected = QFileDialog.getExistingDirectory(self, "选择数据保存目录", str(self.data_dir))
        if selected:
            self.data_dir = Path(selected)
            self.data_dir.mkdir(parents=True, exist_ok=True)
            self.data_dir_label.setText(str(self.data_dir))

    @pyqtSlot(bool)
    def toggle_recording(self, checked: bool):
        if checked:
            try:
                raw_path, parsed_path = self.recorder.start(self.data_dir)
            except Exception as exc:
                self.record_btn.blockSignals(True)
                self.record_btn.setChecked(False)
                self.record_btn.blockSignals(False)
                self.on_error(f"开始记录失败: {exc}")
                return

            self.record_btn.setText("停止记录")
            self.append_status(f"开始记录: {raw_path.name}, {parsed_path.name}")
        else:
            self.recorder.stop()
            self.record_btn.setText("开始记录")
            self.append_status("已停止记录")

    def save_receive_text(self):
        text = self.receive_text.toPlainText()
        if not text.strip():
            self.on_error("接收区没有可保存的数据")
            return

        default_path = self.data_dir / f"received_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        path, _ = QFileDialog.getSaveFileName(self, "保存接收区", str(default_path), "文本文件 (*.txt);;所有文件 (*.*)")
        if not path:
            return

        try:
            Path(path).write_text(text, encoding="utf-8")
            self.append_status(f"接收区已保存: {path}")
        except Exception as exc:
            self.on_error(f"保存接收区失败: {exc}")

    def save_parsed_csv(self):
        if not self.store.samples:
            self.on_error("还没有解析到传感器数据")
            return

        default_path = self.data_dir / f"sensor_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        path, _ = QFileDialog.getSaveFileName(self, "保存解析数据", str(default_path), "CSV 文件 (*.csv);;所有文件 (*.*)")
        if not path:
            return

        try:
            count = self.store.save_csv(Path(path))
            self.append_status(f"已保存 {count} 条解析数据: {path}")
        except Exception as exc:
            self.on_error(f"保存 CSV 失败: {exc}")

    def clear_receive(self):
        self.receive_text.clear()
        self._line_prefix_required = True

    def clear_all_data(self):
        self.clear_receive()
        self.store.clear()
        self.sensor_counts.clear()
        self.sensor_rows.clear()
        self.sensor_colors.clear()
        self.sensor_table.setRowCount(0)
        self.received_bytes = 0
        self.received_lines = 0
        self.parsed_samples = 0
        for plot in self.plot_widgets.values():
            plot.clear_series()
        self.update_counters()
        self.append_status("全部数据已清空")

    def on_max_lines_changed(self, value: int):
        self.receive_text.document().setMaximumBlockCount(value)

    def on_display_points_changed(self, value: int):
        self.store.set_max_points(value)

    def ensure_sensor_curve(self, sensor_id: int):
        if sensor_id in self.sensor_colors:
            return

        self.sensor_colors[sensor_id] = self.COLORS[len(self.sensor_colors) % len(self.COLORS)]

    def update_sensor_table(self, sample: SensorSample):
        sensor_id = sample.sensor_id
        if sensor_id not in self.sensor_rows:
            row = self.sensor_table.rowCount()
            self.sensor_table.insertRow(row)
            self.sensor_rows[sensor_id] = row
        else:
            row = self.sensor_rows[sensor_id]

        values = [
            str(sensor_id),
            f"{sample.x:.6g}",
            f"{sample.y:.6g}",
            f"{sample.z:.6g}",
            str(self.sensor_counts[sensor_id]),
            sample.timestamp.strftime("%H:%M:%S.%f")[:-3],
        ]
        for column, value in enumerate(values):
            item = QTableWidgetItem(value)
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.sensor_table.setItem(row, column, item)

    def update_plots(self):
        if not self.store.samples:
            return

        visible = self.display_points_spin.value()
        latest_index = self.store.samples[-1].sample_index
        x_min = max(0, latest_index - visible + 1)
        x_max = max(visible, latest_index)

        y_values = {"x": [], "y": [], "z": []}

        for sensor_id in self.store.sensor_ids():
            self.ensure_sensor_curve(sensor_id)
            buffers = self.store.by_sensor[sensor_id]
            x_data = list(buffers["sample_index"])
            for axis in ["x", "y", "z"]:
                axis_data = list(buffers[axis])
                self.plot_widgets[axis].set_series(sensor_id, self.sensor_colors[sensor_id], x_data, axis_data)
                y_values[axis].extend(axis_data[-visible:])

        for axis, plot in self.plot_widgets.items():
            y_min, y_max = self.calculate_y_range(y_values[axis])
            plot.set_ranges(x_min, x_max, y_min, y_max)

    def calculate_y_range(self, values):
        if not values:
            return -10.0, 10.0

        y_min = min(values)
        y_max = max(values)
        if y_min == y_max:
            margin = abs(y_min) * 0.1 if y_min else 1.0
        else:
            margin = (y_max - y_min) * 0.08

        y_min -= margin
        y_max += margin

        if -10 < y_min and y_max < 10:
            y_min, y_max = -10, 10

        return y_min, y_max

    def update_counters(self):
        self.counter_label.setText(
            f"接收 {self.received_bytes} 字节 | {self.received_lines} 行 | 解析 {self.parsed_samples} 条 | "
            f"传感器 {len(self.sensor_rows)} 个"
        )

    @staticmethod
    def current_timestamp() -> str:
        return datetime.now().strftime("[%H:%M:%S.%f]")[:-3] + "]"

    def closeEvent(self, event):
        if self.serial.is_connected():
            self.serial.disconnect()
        self.recorder.stop()
        event.accept()
