#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from __future__ import annotations

import csv
import re
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Deque, Dict, Iterable, List, Optional


NUMBER_RE = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?"
SENSOR_RE = re.compile(
    rf"\bsensor\s*(\d+)\s*[:：]\s*({NUMBER_RE})\s*[,，]\s*({NUMBER_RE})\s*[,，]\s*({NUMBER_RE})",
    re.IGNORECASE,
)


@dataclass
class SensorSample:
    sample_index: int
    timestamp: datetime
    sensor_id: int
    x: float
    y: float
    z: float
    raw_line: str


class SensorDataStore:
    """Stores parsed sensor samples and rolling plot data."""

    def __init__(self, max_points: int = 500):
        self.max_points = max_points
        self.samples: List[SensorSample] = []
        self.by_sensor: Dict[int, Dict[str, Deque[float]]] = defaultdict(self._new_sensor_buffer)
        self.latest: Dict[int, SensorSample] = {}
        self._next_index = 0

    def parse_line(self, line: str) -> Optional[SensorSample]:
        match = SENSOR_RE.search(line)
        if not match:
            return None

        sample = SensorSample(
            sample_index=self._next_index,
            timestamp=datetime.now(),
            sensor_id=int(match.group(1)),
            x=float(match.group(2)),
            y=float(match.group(3)),
            z=float(match.group(4)),
            raw_line=line,
        )
        self._next_index += 1
        self.add_sample(sample)
        return sample

    def add_sample(self, sample: SensorSample):
        self.samples.append(sample)
        self.latest[sample.sensor_id] = sample

        buffers = self.by_sensor[sample.sensor_id]
        buffers["sample_index"].append(sample.sample_index)
        buffers["x"].append(sample.x)
        buffers["y"].append(sample.y)
        buffers["z"].append(sample.z)

    def sensor_ids(self) -> List[int]:
        return sorted(self.by_sensor.keys())

    def clear(self):
        self.samples.clear()
        self.by_sensor.clear()
        self.latest.clear()
        self._next_index = 0

    def set_max_points(self, max_points: int):
        self.max_points = max_points
        old_samples = list(self.samples)
        self.by_sensor = defaultdict(self._new_sensor_buffer)
        self.latest.clear()
        for sample in old_samples:
            self.add_sample(sample)

    def save_csv(self, path: Path) -> int:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="", encoding="utf-8-sig") as file:
            writer = csv.writer(file)
            writer.writerow(["timestamp", "sample_index", "sensor_id", "x", "y", "z", "raw_line"])
            for sample in self.samples:
                writer.writerow(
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
        return len(self.samples)

    def iter_samples(self) -> Iterable[SensorSample]:
        return iter(self.samples)

    def _new_sensor_buffer(self):
        return {
            "sample_index": deque(maxlen=self.max_points),
            "x": deque(maxlen=self.max_points),
            "y": deque(maxlen=self.max_points),
            "z": deque(maxlen=self.max_points),
        }
