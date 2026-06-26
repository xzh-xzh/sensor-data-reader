#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from __future__ import annotations

import threading
import time
from typing import Optional

import serial
import serial.tools.list_ports
from PyQt6.QtCore import QObject, pyqtSignal
from serial import Serial


class SerialController(QObject):
    """Small Qt-aware serial port wrapper.

    It emits raw byte chunks for immediate display and complete decoded lines
    for higher-level parsing.
    """

    connected_changed = pyqtSignal(bool)
    raw_received = pyqtSignal(bytes)
    line_received = pyqtSignal(str)
    error = pyqtSignal(str)
    status = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self._serial: Optional[Serial] = None
        self._read_thread: Optional[threading.Thread] = None
        self._reading = False
        self._lock = threading.Lock()
        self._connection_info = {}

    def available_ports(self):
        return list(serial.tools.list_ports.comports())

    def is_connected(self) -> bool:
        with self._lock:
            return self._serial is not None and self._serial.is_open

    def connection_info(self) -> dict:
        return dict(self._connection_info)

    def connect_port(
        self,
        port: str,
        baudrate: int,
        data_bits: int = 8,
        parity: str = "N",
        stop_bits: float = 1.0,
        timeout: float = 0.05,
    ) -> bool:
        if self.is_connected():
            self.disconnect()

        try:
            ser = Serial(
                port=port,
                baudrate=baudrate,
                bytesize=data_bits,
                parity=parity,
                stopbits=stop_bits,
                timeout=timeout,
            )
        except Exception as exc:
            self.error.emit(f"连接失败: {exc}")
            return False

        with self._lock:
            self._serial = ser
            self._reading = True
            self._connection_info = {
                "port": port,
                "baudrate": baudrate,
                "data_bits": data_bits,
                "parity": parity,
                "stop_bits": stop_bits,
            }

        self._read_thread = threading.Thread(target=self._read_loop, name="serial-reader", daemon=True)
        self._read_thread.start()
        self.connected_changed.emit(True)
        self.status.emit(f"已连接 {port} @ {baudrate}")
        return True

    def disconnect(self) -> bool:
        if not self.is_connected():
            return False

        self._reading = False
        thread = self._read_thread
        if thread and thread.is_alive() and thread is not threading.current_thread():
            thread.join(timeout=1.0)

        self._close_port()
        self.connected_changed.emit(False)
        self.status.emit("串口已断开")
        return True

    def send(self, payload: str, hex_mode: bool = False) -> bool:
        with self._lock:
            ser = self._serial

        if ser is None or not ser.is_open:
            self.error.emit("串口未连接")
            return False

        try:
            if hex_mode:
                clean = "".join(payload.split())
                data = bytes.fromhex(clean)
            else:
                data = payload.encode("utf-8")
            ser.write(data)
            ser.flush()
            return True
        except ValueError as exc:
            self.error.emit(f"HEX 数据格式错误: {exc}")
            return False
        except Exception as exc:
            self.error.emit(f"发送失败: {exc}")
            return False

    def _read_loop(self):
        buffer = bytearray()

        while self._reading:
            try:
                with self._lock:
                    ser = self._serial

                if ser is None or not ser.is_open:
                    break

                waiting = ser.in_waiting
                data = ser.read(waiting if waiting > 0 else 1)
                if not data:
                    time.sleep(0.005)
                    continue

                self.raw_received.emit(data)
                buffer.extend(data)

                while b"\n" in buffer:
                    line, _, rest = buffer.partition(b"\n")
                    buffer = bytearray(rest)
                    text = line.rstrip(b"\r").decode("utf-8", errors="replace").strip()
                    if text:
                        self.line_received.emit(text)

            except Exception as exc:
                self.error.emit(f"读取失败: {exc}")
                self._reading = False
                self._close_port()
                self.connected_changed.emit(False)
                break

    def _close_port(self):
        with self._lock:
            ser = self._serial
            self._serial = None
            self._connection_info = {}

        if ser is not None:
            try:
                if ser.is_open:
                    ser.close()
            except Exception as exc:
                self.error.emit(f"关闭串口失败: {exc}")
