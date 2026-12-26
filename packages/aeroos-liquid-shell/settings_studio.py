#!/usr/bin/env python3
"""Aero Glass Studio — iOS 26 Liquid Glass Customization & System Settings."""
import platform
import subprocess
import sys

import psutil
from PyQt6.QtCore import Qt, QRectF
from PyQt6.QtGui import QPainter
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from glass_config import PRESETS, load_config, save_config
from glass_renderer import enable_x11_blur, paint_liquid_glass_rect


class GlassStudioWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.cfg = load_config()
        self.setWindowTitle("Aero Glass Studio")
        self.resize(960, 640)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        root = QHBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(20)

        # Sidebar
        sidebar = QVBoxLayout()
        sidebar.setSpacing(8)
        logo = QLabel("✦ Aero Glass Studio")
        logo.setStyleSheet("color: #ffffff; font-size: 18px; font-weight: 800; padding: 8px 4px; background: transparent;")
        sidebar.addWidget(logo)

        self.stack = QStackedWidget()
        nav_items = ["Liquid Glass", "Taskbar & Windows", "Wallpapers", "System & About"]
        for idx, name in enumerate(nav_items):
            btn = QPushButton(name)
            btn.setFixedSize(200, 42)
            btn.setStyleSheet(
                """
                QPushButton {
                    text-align: left;
                    padding: 0 16px;
                    background: rgba(255,255,255,0.08);
                    border: 1px solid rgba(255,255,255,0.14);
                    border-radius: 12px;
                    color: #f8fafc;
                    font-size: 13px;
                    font-weight: 600;
                }
                QPushButton:hover { background: rgba(59,130,246,0.38); }
                """
            )
            btn.clicked.connect(lambda _=False, i=idx: self.stack.setCurrentIndex(i))
            sidebar.addWidget(btn)
        sidebar.addStretch()
        root.addLayout(sidebar)

        # Pages
        self.stack.addWidget(self._build_glass_page())
        self.stack.addWidget(self._build_taskbar_page())
        self.stack.addWidget(self._build_wallpaper_page())
        self.stack.addWidget(self._build_about_page())
        root.addWidget(self.stack, 1)

    def _apply(self, patch: dict):
        self.cfg.update(patch)
        save_config(self.cfg)
        self.update()

    def _build_glass_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(14)

        h = QLabel("Liquid Glass Material & Refraction")
        h.setStyleSheet("color: #ffffff; font-size: 20px; font-weight: 700; background: transparent;")
        lay.addWidget(h)

        # Presets grid
        p_grid = QGridLayout()
        for idx, (name, pdata) in enumerate(PRESETS.items()):
            b = QPushButton(name)
            b.setFixedHeight(44)
            b.setStyleSheet(
                f"""
                QPushButton {{
                    background: {pdata['accentColor']}55;
                    border: 1px solid rgba(255,255,255,0.28);
                    border-radius: 14px;
                    color: #ffffff;
                    font-weight: 700;
                }}
                QPushButton:hover {{ border-color: #ffffff; }}
                """
            )
            b.clicked.connect(lambda _=False, d=pdata: self._apply(dict(d)))
            p_grid.addWidget(b, idx // 3, idx % 3)
        lay.addLayout(p_grid)

        # Sliders
        sliders = [
            ("Glass Opacity", "glassOpacity", 20, 90, 100.0),
            ("Blur Radius", "blurRadius", 4, 48, 1.0),
            ("Corner Curvature", "cornerRadius", 4, 28, 1.0),
            ("Specular Rim Light", "rimIntensity", 0, 100, 100.0),
        ]
        for label, key, lo, hi, scale in sliders:
            row = QHBoxLayout()
            lbl = QLabel(label)
            lbl.setFixedWidth(160)
            lbl.setStyleSheet("color: #e2e8f0; font-size: 13px; font-weight: 600; background: transparent;")
            s = QSlider(Qt.Orientation.Horizontal)
            s.setRange(lo, hi)
            s.setValue(int(self.cfg.get(key, lo) * scale))
            s.valueChanged.connect(lambda v, k=key, sc=scale: self._apply({k: v / sc if sc != 1.0 else v}))
            row.addWidget(lbl)
            row.addWidget(s)
            lay.addLayout(row)

        chk_dark = QCheckBox("Dark Obsidian Glass Mode")
        chk_dark.setChecked(bool(self.cfg.get("darkMode", True)))
        chk_dark.setStyleSheet("color: #f8fafc; font-size: 13px; font-weight: 600;")
        chk_dark.toggled.connect(lambda v: self._apply({"darkMode": v}))
        lay.addWidget(chk_dark)
        lay.addStretch()
        return w

    def _build_taskbar_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(14)

        h = QLabel("Taskbar, Widgets & Window Controls")
        h.setStyleSheet("color: #ffffff; font-size: 20px; font-weight: 700; background: transparent;")
        lay.addWidget(h)

        for label, key in [
            ("Floating Pill Taskbar (iOS / Win11 Hybrid)", "taskbarFloating"),
            ("Center Taskbar Icons (Windows 11 Style)", "taskbarCentered"),
            ("Show Desktop Spatial Glass Widgets", "showWidgets"),
        ]:
            c = QCheckBox(label)
            c.setChecked(bool(self.cfg.get(key, True)))
            c.setStyleSheet("color: #f8fafc; font-size: 13px; font-weight: 600;")
            c.toggled.connect(lambda v, k=key: self._apply({k: v}))
            lay.addWidget(c)

        row = QHBoxLayout()
        lbl = QLabel("Window Control Buttons:")
        lbl.setStyleSheet("color: #e2e8f0; font-size: 13px; font-weight: 600;")
        cmb = QComboBox()
        cmb.addItems(["ios-pills", "win11-fluent"])
        cmb.setCurrentText(self.cfg.get("buttonStyle", "ios-pills"))
        cmb.currentTextChanged.connect(lambda t: self._apply({"buttonStyle": t}))
        row.addWidget(lbl)
        row.addWidget(cmb)
        row.addStretch()
        lay.addLayout(row)
        lay.addStretch()
        return w

    def _build_wallpaper_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(14)
        h = QLabel("4K Procedural Liquid Glass Wallpapers")
        h.setStyleSheet("color: #ffffff; font-size: 20px; font-weight: 700; background: transparent;")
        lay.addWidget(h)
        grid = QGridLayout()
        for idx, (name, pdata) in enumerate(PRESETS.items()):
            b = QPushButton(f"Apply {name}")
            b.setFixedHeight(56)
            b.setStyleSheet(
                """
                QPushButton {
                    background: rgba(255,255,255,0.10);
                    border: 1px solid rgba(255,255,255,0.22);
                    border-radius: 16px;
                    color: #ffffff;
                    font-weight: 700;
                }
                QPushButton:hover { background: rgba(59,130,246,0.45); }
                """
            )
            b.clicked.connect(lambda _=False, wp=pdata["wallpaper"]: self._apply({"wallpaper": wp}))
            grid.addWidget(b, idx // 2, idx % 2)
        lay.addLayout(grid)
        lay.addStretch()
        return w

    def _build_about_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(10)
        h = QLabel("About AeroOS 2 (Liquid Glass Edition)")
        h.setStyleSheet("color: #ffffff; font-size: 20px; font-weight: 700; background: transparent;")
        lay.addWidget(h)

        mem_gb = psutil.virtual_memory().total / (1024 ** 3)
        info = [
            "OS: AeroOS 2.0 (Debian 13 Trixie Base, APT Native)",
            f"Kernel: {platform.release()} ({platform.machine()})",
            f"CPU Cores: {psutil.cpu_count(logical=True)}",
            f"Memory: {mem_gb:.1f} GB",
            "Desktop: AeroOS Liquid Glass Shell + KWin 6 KDecoration3",
        ]
        for line in info:
            l = QLabel(line)
            l.setStyleSheet("color: #e2e8f0; font-size: 14px; background: transparent;")
            lay.addWidget(l)

        btn_upd = QPushButton("Check for APT Updates")
        btn_upd.setFixedWidth(220)
        btn_upd.setStyleSheet(
            "QPushButton { background: #3b82f6; border-radius: 12px; color: #fff; padding: 10px; font-weight: 700; }"
        )
        btn_upd.clicked.connect(lambda: subprocess.Popen(["qterminal", "-e", "sudo apt update && sudo apt upgrade"]))
        lay.addWidget(btn_upd)
        lay.addStretch()
        return w

    def showEvent(self, event):
        enable_x11_blur(int(self.winId()))
        super().showEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        screen = QApplication.primaryScreen().geometry()
        paint_liquid_glass_rect(
            p,
            QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5),
            self.cfg,
            screen_geo=screen,
            global_pos=self.pos(),
            radius=20,
            opacity_override=0.76,
        )


def main():
    app = QApplication(sys.argv)
    win = GlassStudioWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
