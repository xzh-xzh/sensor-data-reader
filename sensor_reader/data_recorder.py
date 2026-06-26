#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
from typing import Optional, Tuple

from .sensor_data import SensorSample


class DataRecorder:
    """Records raw serial text and parsed sensor samples."""

    def __init__(self):
        self.raw_file = None
        self.parsed_file = None
        self.parsed_writer: Optional[csv.writer] = None
        self.raw_path: Optional[Path] = None
        self.parsed_path: Optional[Path] = None

    @property
    def is_recording(self) -> bool:
        return self.raw_file is not None or self.parsed_file is not None

    def start(self, directory: Path) -> Tuple[Path, Path]:
        self.stop()
        directory.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        self.raw_path = directory / f"raw_{stamp}.txt"
        self.parsed_path = directory / f"parsed_{stamp}.csv"

        self.raw_file = self.raw_path.open("w", encoding="utf-8")
        self.parsed_file = self.parsed_path.open("w", newline="", encoding="utf-8-sig")
        self.parsed_writer = csv.writer(self.parsed_file)
        self.parsed_writer.writerow(["timestamp", "sample_index", "sensor_id", "x", "y", "z", "raw_line"])

        self.raw_file.write(f"# 开始记录: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        return self.raw_path, self.parsed_path

    def stop(self):
        if self.raw_file is not None:
            self.raw_file.write(f"\n# 停止记录: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            self.raw_file.close()
        if self.parsed_file is not None:
            self.parsed_file.close()

        self.raw_file = None
        self.parsed_file = None
        self.parsed_writer = None

    def record_raw(self, data: bytes, hex_mode: bool = False):
        if self.raw_file is None:
            return

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        if hex_mode:
            text = " ".join(f"{byte:02X}" for byte in data)
        else:
            text = data.decode("utf-8", errors="replace").rstrip("\r\n")

        if text:
            self.raw_file.write(f"[{timestamp}] {text}\n")
            self.raw_file.flush()

    def record_sample(self, sample: SensorSample):
        if self.parsed_writer is None or self.parsed_file is None:
            return

        self.parsed_writer.writerow(
            [
                sample.timestamp.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3],
                sample.sample_index,
                sample.sensor_id,
                sample.x,
                sample.y,
                sample.z,
                sample.raw_line,
            ]
        )
        self.parsed_file.flush()
