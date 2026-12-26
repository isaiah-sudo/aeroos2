#!/usr/bin/env python3
"""Aero System Monitor — Liquid Glass Task Manager."""
import sys
import psutil
from PyQt6.QtCore import Qt, QTimer, QRectF
from PyQt6.QtGui import QPainter
from PyQt6.QtWidgets import QApplication, QLabel, QProgressBar, QVBoxLayout, QWidget

sys.path.insert(0, "/opt/aeroos/shell")
try:
    from glass_config import load_config
    from glass_renderer import enable_x11_blur, paint_liquid_glass_rect
except Exception:
    def load_config(): return {"tintColor": "#16223c", "glassOpacity": 0.65, "blurRadius": 28, "cornerRadius": 20, "rimIntensity": 0.72}
    def enable_x11_blur(_): pass
    def paint_liquid_glass_rect(*_a, **_kw): pass


class MonitorWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.cfg = load_config()
        self.setWindowTitle("Aero System Monitor")
        self.resize(560, 400)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 24, 24, 24)
        lay.setSpacing(14)

        h = QLabel("✦  Aero System Monitor")
        h.setStyleSheet("color: #ffffff; font-size: 20px; font-weight: 800; background: transparent;")
        lay.addWidget(h)

        self.lbl_cpu = QLabel("CPU Usage: 0%")
        self.lbl_cpu.setStyleSheet("color: #e2e8f0; font-size: 14px; font-weight: 600;")
        self.bar_cpu = QProgressBar()
        self.lbl_mem = QLabel("Memory Usage: 0%")
        self.lbl_mem.setStyleSheet("color: #e2e8f0; font-size: 14px; font-weight: 600;")
        self.bar_mem = QProgressBar()
        for b in (self.bar_cpu, self.bar_mem):
            b.setStyleSheet("QProgressBar { background: rgba(255,255,255,0.12); border-radius: 8px; height: 14px; color: #fff; } QProgressBar::chunk { background: #38bdf8; border-radius: 8px; }")
        lay.addWidget(self.lbl_cpu)
        lay.addWidget(self.bar_cpu)
        lay.addWidget(self.lbl_mem)
        lay.addWidget(self.bar_mem)
        lay.addStretch()

        self.t = QTimer()
        self.t.timeout.connect(self._tick)
        self.t.start(1000)
        self._tick()

    def _tick(self):
        cpu = int(psutil.cpu_percent())
        mem = psutil.virtual_memory()
        self.lbl_cpu.setText(f"CPU Usage: {cpu}%  ({psutil.cpu_count()} cores)")
        self.bar_cpu.setValue(cpu)
        self.lbl_mem.setText(f"Memory: {mem.used/(1024**3):.1f} GB / {mem.total/(1024**3):.1f} GB ({mem.percent:.0f}%)")
        self.bar_mem.setValue(int(mem.percent))

    def showEvent(self, event):
        enable_x11_blur(int(self.winId()))
        super().showEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        screen = QApplication.primaryScreen().geometry()
        paint_liquid_glass_rect(p, QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), self.cfg, screen_geo=screen, global_pos=self.pos(), radius=20, opacity_override=0.78)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = MonitorWindow()
    w.show()
    sys.exit(app.exec())
