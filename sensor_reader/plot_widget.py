#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from __future__ import annotations

from typing import Dict, Iterable, List, Tuple

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QPainter, QPen, QPolygonF
from PyQt6.QtWidgets import QSizePolicy, QWidget


class RealtimePlotWidget(QWidget):
    """Lightweight line plot for live serial data."""

    def __init__(self, title: str, axis_label: str, title_color: str):
        super().__init__()
        self.title = title
        self.axis_label = axis_label
        self.title_color = QColor(title_color)
        self.x_min = 0.0
        self.x_max = 500.0
        self.y_min = -10.0
        self.y_max = 10.0
        self.series: Dict[int, Tuple[QColor, List[float], List[float]]] = {}

        self.setMinimumHeight(145)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def set_series(self, sensor_id: int, color: Tuple[int, int, int], x_data: Iterable[float], y_data: Iterable[float]):
        self.series[sensor_id] = (QColor(*color), list(x_data), list(y_data))
        self.update()

    def set_ranges(self, x_min: float, x_max: float, y_min: float, y_max: float):
        self.x_min = float(x_min)
        self.x_max = float(x_max if x_max > x_min else x_min + 1)
        self.y_min = float(y_min)
        self.y_max = float(y_max if y_max > y_min else y_min + 1)
        self.update()

    def clear_series(self):
        self.series.clear()
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor("#111315"))

        plot_rect = QRectF(52, 30, max(10, self.width() - 68), max(10, self.height() - 58))
        self.draw_grid(painter, plot_rect)
        self.draw_labels(painter, plot_rect)
        self.draw_series(painter, plot_rect)
        self.draw_legend(painter, plot_rect)

    def draw_grid(self, painter: QPainter, rect: QRectF):
        painter.setPen(QPen(QColor("#303134"), 1))
        for index in range(6):
            x = rect.left() + rect.width() * index / 5
            y = rect.top() + rect.height() * index / 5
            painter.drawLine(QPointF(x, rect.top()), QPointF(x, rect.bottom()))
            painter.drawLine(QPointF(rect.left(), y), QPointF(rect.right(), y))

        painter.setPen(QPen(QColor("#5f6368"), 1))
        painter.drawRect(rect)

    def draw_labels(self, painter: QPainter, rect: QRectF):
        painter.setFont(QFont("Microsoft YaHei UI", 9))
        painter.setPen(self.title_color)
        painter.drawText(12, 20, self.title)

        painter.setPen(QColor("#bdc1c6"))
        painter.drawText(8, int(rect.center().y()), self.axis_label)
        painter.drawText(int(rect.left()), self.height() - 8, f"{self.x_min:.0f}")
        painter.drawText(int(rect.right()) - 45, self.height() - 8, f"{self.x_max:.0f}")
        painter.drawText(8, int(rect.top()) + 10, f"{self.y_max:.3g}")
        painter.drawText(8, int(rect.bottom()), f"{self.y_min:.3g}")

    def draw_series(self, painter: QPainter, rect: QRectF):
        x_span = self.x_max - self.x_min
        y_span = self.y_max - self.y_min
        if x_span <= 0 or y_span <= 0:
            return

        for color, x_data, y_data in self.series.values():
            if len(x_data) < 2 or len(y_data) < 2:
                continue

            points = QPolygonF()
            for x_value, y_value in zip(x_data, y_data):
                if x_value < self.x_min or x_value > self.x_max:
                    continue
                x = rect.left() + (x_value - self.x_min) / x_span * rect.width()
                y = rect.bottom() - (y_value - self.y_min) / y_span * rect.height()
                points.append(QPointF(x, y))

            if len(points) >= 2:
                painter.setPen(QPen(color, 2))
                painter.drawPolyline(points)

    def draw_legend(self, painter: QPainter, rect: QRectF):
        if not self.series:
            return

        painter.setFont(QFont("Microsoft YaHei UI", 8))
        x = rect.right() - 72
        y = rect.top() + 10
        for sensor_id, (color, _, _) in sorted(self.series.items()):
            painter.setPen(QPen(color, 2))
            painter.drawLine(QPointF(x, y), QPointF(x + 18, y))
            painter.setPen(QColor("#e8eaed"))
            painter.drawText(int(x + 24), int(y + 4), f"S{sensor_id}")
            y += 16
