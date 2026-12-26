#!/usr/bin/env python3
"""AeroOS 2 Liquid Glass Desktop Shell: Desktop, Taskbar, Start Menu & Control Center."""
import os
import signal
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import psutil
from PyQt6.QtCore import QPoint, QRect, QRectF, QSize, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QIcon, QPainter, QPainterPath, QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSlider,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from glass_config import PRESETS, load_config, save_config
from glass_renderer import enable_x11_blur, paint_liquid_glass_rect


PINNED_APPS = [
    ("Files", "system-file-manager", ["pcmanfm-qt"]),
    ("Terminal", "utilities-terminal", ["qterminal"]),
    ("Aero Browser", "web-browser", ["aeroos-browser"]),
    ("Aero Store", "system-software-install", ["aeroos-store"]),
    ("Glass Studio", "preferences-desktop-theme", ["aeroos-settings"]),
    ("Task Manager", "utilities-system-monitor", ["aeroos-monitor"]),
    ("Notes", "accessories-text-editor", ["featherpad"]),
    ("Install AeroOS", "drive-harddisk", ["aeroos-installer"]),
]


def launch_cmd(cmd: list[str]) -> None:
    try:
        subprocess.Popen(cmd, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


class GlassCard(QWidget):
    """Reusable Liquid Glass container widget."""

    def __init__(self, cfg_getter, radius=None, opacity=None, parent=None):
        super().__init__(parent)
        self._cfg_getter = cfg_getter
        self._radius = radius
        self._opacity = opacity
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

    def paintEvent(self, event):
        p = QPainter(self)
        screen = QApplication.primaryScreen().geometry()
        paint_liquid_glass_rect(
            p,
            QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5),
            self._cfg_getter(),
            screen_geo=screen,
            global_pos=self.mapToGlobal(QPoint(0, 0)),
            radius=self._radius,
            opacity_override=self._opacity,
        )


class DesktopWindow(QWidget):
    """Fullscreen desktop wallpaper + Liquid Glass spatial widgets & desktop icons."""

    def __init__(self, shell):
        super().__init__()
        self.shell = shell
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnBottomHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_X11NetWmWindowTypeDesktop, True)
        self._pixmap = QPixmap()
        self._last_wall = ""

        self.layout_root = QHBoxLayout(self)
        self.layout_root.setContentsMargins(36, 36, 36, 96)

        # Left column: clean Windows-style desktop icons
        left_col = QVBoxLayout()
        left_col.setSpacing(14)
        desktop_items = [
            ("Install AeroOS 2", "drive-harddisk", ["aeroos-installer"]),
            ("Glass Studio", "preferences-desktop-theme", ["aeroos-settings"]),
            ("Aero Store", "system-software-install", ["aeroos-store"]),
            ("Files", "system-file-manager", ["pcmanfm-qt"]),
            ("Terminal", "utilities-terminal", ["qterminal"]),
        ]
        for label, icon_name, cmd in desktop_items:
            btn = QToolButton()
            btn.setText(label)
            btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            btn.setIcon(QIcon.fromTheme(icon_name))
            btn.setIconSize(QSize(42, 42))
            btn.setFixedSize(102, 90)
            btn.setStyleSheet(
                """
                QToolButton {
                    background: rgba(255,255,255,0.06);
                    border: 1px solid rgba(255,255,255,0.14);
                    border-radius: 16px;
                    color: #f8fafc;
                    font-size: 11px;
                    font-weight: 600;
                    padding: 8px 4px;
                }
                QToolButton:hover {
                    background: rgba(255,255,255,0.18);
                    border-color: rgba(165,225,255,0.60);
                }
                """
            )
            btn.clicked.connect(lambda _=False, c=cmd: launch_cmd(c))
            left_col.addWidget(btn)
        left_col.addStretch()
        self.layout_root.addLayout(left_col)
        self.layout_root.addStretch()

        # Right column: iOS-inspired Liquid Glass Spatial Widgets
        self.widget_col = QVBoxLayout()
        self.widget_col.setSpacing(16)

        self.clock_card = GlassCard(lambda: self.shell.cfg, radius=24, opacity=0.45)
        self.clock_card.setFixedSize(270, 128)
        cl = QVBoxLayout(self.clock_card)
        cl.setContentsMargins(20, 16, 20, 16)
        self.lbl_big_time = QLabel("12:00")
        self.lbl_big_time.setStyleSheet("color: #ffffff; font-size: 42px; font-weight: 700; background: transparent;")
        self.lbl_big_date = QLabel("Friday, Dec 25")
        self.lbl_big_date.setStyleSheet("color: rgba(235,245,255,0.85); font-size: 14px; font-weight: 500; background: transparent;")
        cl.addWidget(self.lbl_big_time)
        cl.addWidget(self.lbl_big_date)
        self.widget_col.addWidget(self.clock_card)

        self.sys_card = GlassCard(lambda: self.shell.cfg, radius=24, opacity=0.48)
        self.sys_card.setFixedSize(270, 118)
        sl = QVBoxLayout(self.sys_card)
        sl.setContentsMargins(20, 16, 20, 16)
        title = QLabel("SYSTEM TELEMETRY")
        title.setStyleSheet("color: rgba(165,225,255,0.9); font-size: 11px; font-weight: 700; letter-spacing: 1px; background: transparent;")
        self.lbl_cpu = QLabel("CPU: 4%   •   RAM: 1.2 GB")
        self.lbl_cpu.setStyleSheet("color: #f8fafc; font-size: 14px; font-weight: 600; background: transparent;")
        self.lbl_glass = QLabel("Glass: Crystal Aurora")
        self.lbl_glass.setStyleSheet("color: rgba(226,232,240,0.8); font-size: 12px; background: transparent;")
        sl.addWidget(title)
        sl.addWidget(self.lbl_cpu)
        sl.addWidget(self.lbl_glass)
        self.widget_col.addWidget(self.sys_card)
        self.widget_col.addStretch()

        self.layout_root.addLayout(self.widget_col)
        self.apply_config()

    def apply_config(self):
        geo = QApplication.primaryScreen().geometry()
        self.setGeometry(geo)
        wall = self.shell.cfg.get("wallpaper", "")
        if wall != self._last_wall and os.path.exists(wall):
            self._pixmap = QPixmap(wall).scaled(
                geo.size(),
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation,
            )
            self._last_wall = wall
        show_w = bool(self.shell.cfg.get("showWidgets", True))
        self.clock_card.setVisible(show_w)
        self.sys_card.setVisible(show_w)
        self.lbl_glass.setText(f"Glass: {self.shell.cfg.get('preset', 'Custom')}")
        self.update()

    def refresh_telemetry(self):
        now = datetime.now()
        self.lbl_big_time.setText(now.strftime("%H:%M"))
        self.lbl_big_date.setText(now.strftime("%A, %b %d"))
        cpu = psutil.cpu_percent(interval=None)
        mem = psutil.virtual_memory()
        used_gb = mem.used / (1024 ** 3)
        self.lbl_cpu.setText(f"CPU: {cpu:.0f}%   •   RAM: {used_gb:.1f} GB")

    def paintEvent(self, event):
        p = QPainter(self)
        if not self._pixmap.isNull():
            p.drawPixmap(0, 0, self._pixmap)
        else:
            p.fillRect(self.rect(), QColor(14, 22, 44))


class StartMenuPopup(QWidget):
    """Floating Liquid Glass Start Menu."""

    def __init__(self, shell):
        super().__init__()
        self.shell = shell
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Popup
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(560, 520)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 20)
        root.setSpacing(16)

        self.search = QLineEdit()
        self.search.setPlaceholderText("Search apps, settings, and files...")
        self.search.setStyleSheet(
            """
            QLineEdit {
                background: rgba(255,255,255,0.12);
                border: 1px solid rgba(255,255,255,0.25);
                border-radius: 16px;
                color: #ffffff;
                padding: 10px 16px;
                font-size: 14px;
            }
            """
        )
        self.search.textChanged.connect(self._filter_apps)
        root.addWidget(self.search)

        hdr = QLabel("Pinned")
        hdr.setStyleSheet("color: #f8fafc; font-size: 14px; font-weight: 700; background: transparent;")
        root.addWidget(hdr)

        self.grid_widget = QWidget()
        self.grid = QGridLayout(self.grid_widget)
        self.grid.setSpacing(12)
        self.app_buttons = []
        for idx, (name, icon_name, cmd) in enumerate(PINNED_APPS):
            b = QToolButton()
            b.setText(name)
            b.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            b.setIcon(QIcon.fromTheme(icon_name))
            b.setIconSize(QSize(36, 36))
            b.setFixedSize(116, 86)
            b.setStyleSheet(
                """
                QToolButton {
                    background: rgba(255,255,255,0.08);
                    border: 1px solid rgba(255,255,255,0.16);
                    border-radius: 16px;
                    color: #f8fafc;
                    font-size: 12px;
                    font-weight: 600;
                    padding: 8px 4px;
                }
                QToolButton:hover {
                    background: rgba(59,130,246,0.38);
                    border-color: rgba(165,225,255,0.70);
                }
                """
            )
            b.clicked.connect(lambda _=False, c=cmd: (self.hide(), launch_cmd(c)))
            self.app_buttons.append((name.lower(), b))
            self.grid.addWidget(b, idx // 4, idx % 4)
        root.addWidget(self.grid_widget)
        root.addStretch()

        # Footer: User pill + Power actions
        footer = QHBoxLayout()
        user = os.environ.get("USER", "AeroUser")
        u_lbl = QLabel(f"●  {user}")
        u_lbl.setStyleSheet("color: #e2e8f0; font-size: 13px; font-weight: 600; background: transparent;")
        footer.addWidget(u_lbl)
        footer.addStretch()

        for text, cmd in [("Settings", ["aeroos-settings"]), ("Restart", ["systemctl", "reboot"]), ("Shut Down", ["systemctl", "poweroff"])]:
            pb = QPushButton(text)
            pb.setStyleSheet(
                """
                QPushButton {
                    background: rgba(255,255,255,0.10);
                    border: 1px solid rgba(255,255,255,0.20);
                    border-radius: 10px;
                    color: #f8fafc;
                    padding: 6px 12px;
                    font-size: 12px;
                }
                QPushButton:hover { background: rgba(255,255,255,0.22); }
                """
            )
            pb.clicked.connect(lambda _=False, c=cmd: (self.hide(), launch_cmd(c)))
            footer.addWidget(pb)
        root.addLayout(footer)

    def _filter_apps(self, text: str):
        q = text.strip().lower()
        for name, btn in self.app_buttons:
            btn.setVisible(not q or q in name)

    def showEvent(self, event):
        enable_x11_blur(int(self.winId()))
        super().showEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        screen = QApplication.primaryScreen().geometry()
        paint_liquid_glass_rect(
            p,
            QRectF(self.rect()).adjusted(1, 1, -1, -1),
            self.shell.cfg,
            screen_geo=screen,
            global_pos=self.pos(),
            radius=24,
        )


class ControlCenterPopup(QWidget):
    """iOS + Windows 11 Liquid Glass Control Center."""

    def __init__(self, shell):
        super().__init__()
        self.shell = shell
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Popup
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(360, 340)

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(14)

        title = QLabel("Control Center")
        title.setStyleSheet("color: #ffffff; font-size: 15px; font-weight: 700; background: transparent;")
        root.addWidget(title)

        grid = QGridLayout()
        grid.setSpacing(10)
        tiles = [
            ("Wi-Fi\nConnected", True, None),
            ("Bluetooth\nOn", True, None),
            ("Dark Glass\nToggle", False, self.shell.toggle_dark_mode),
            ("Next Preset\nLiquid Glass", False, self.shell.cycle_preset),
        ]
        for idx, (label, active, cb) in enumerate(tiles):
            b = QPushButton(label)
            b.setFixedHeight(68)
            bg = "rgba(59,130,246,0.48)" if active else "rgba(255,255,255,0.12)"
            b.setStyleSheet(
                f"""
                QPushButton {{
                    background: {bg};
                    border: 1px solid rgba(255,255,255,0.24);
                    border-radius: 16px;
                    color: #ffffff;
                    font-size: 12px;
                    font-weight: 600;
                }}
                QPushButton:hover {{ background: rgba(59,130,246,0.65); }}
                """
            )
            if cb:
                b.clicked.connect(cb)
            grid.addWidget(b, idx // 2, idx % 2)
        root.addLayout(grid)

        for lbl_txt in ["Volume", "Glass Opacity"]:
            row = QHBoxLayout()
            l = QLabel(lbl_txt)
            l.setFixedWidth(95)
            l.setStyleSheet("color: #e2e8f0; font-size: 12px; font-weight: 600; background: transparent;")
            s = QSlider(Qt.Orientation.Horizontal)
            s.setRange(20, 90)
            s.setValue(int(self.shell.cfg.get("glassOpacity", 0.56) * 100) if lbl_txt == "Glass Opacity" else 75)
            if lbl_txt == "Glass Opacity":
                s.valueChanged.connect(lambda v: self.shell.update_cfg({"glassOpacity": v / 100.0}))
            row.addWidget(l)
            row.addWidget(s)
            root.addLayout(row)

        root.addStretch()

    def showEvent(self, event):
        enable_x11_blur(int(self.winId()))
        super().showEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        screen = QApplication.primaryScreen().geometry()
        paint_liquid_glass_rect(
            p,
            QRectF(self.rect()).adjusted(1, 1, -1, -1),
            self.shell.cfg,
            screen_geo=screen,
            global_pos=self.pos(),
            radius=24,
        )


class LiquidTaskbar(QWidget):
    """Windows 11 + iOS Liquid Glass Taskbar."""

    def __init__(self, shell):
        super().__init__()
        self.shell = shell
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_X11NetWmWindowTypeDock, True)

        self.root = QHBoxLayout(self)
        self.root.setContentsMargins(14, 6, 14, 6)
        self.root.setSpacing(8)

        self.left_spacer = QWidget()
        self.left_spacer.setStyleSheet("background: transparent;")

        # Start button
        self.btn_start = QPushButton("❖")
        self.btn_start.setFixedSize(42, 42)
        self.btn_start.setStyleSheet(
            """
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #38bdf8, stop:1 #6366f1);
                border: 1px solid rgba(255,255,255,0.45);
                border-radius: 14px;
                color: #ffffff;
                font-size: 20px;
                font-weight: 700;
            }
            QPushButton:hover { border-color: #ffffff; }
            """
        )
        self.btn_start.clicked.connect(self.shell.toggle_start_menu)

        # Pinned app buttons
        self.pinned_box = QHBoxLayout()
        self.pinned_box.setSpacing(6)
        for name, icon_name, cmd in PINNED_APPS[:6]:
            b = QPushButton()
            b.setToolTip(name)
            b.setIcon(QIcon.fromTheme(icon_name))
            b.setIconSize(QSize(24, 24))
            b.setFixedSize(42, 42)
            b.setStyleSheet(
                """
                QPushButton {
                    background: rgba(255,255,255,0.08);
                    border: 1px solid rgba(255,255,255,0.14);
                    border-radius: 12px;
                }
                QPushButton:hover {
                    background: rgba(255,255,255,0.22);
                    border-color: rgba(165,225,255,0.65);
                }
                """
            )
            b.clicked.connect(lambda _=False, c=cmd: launch_cmd(c))
            self.pinned_box.addWidget(b)

        # System Tray + Clock
        self.btn_tray = QPushButton("Wi-Fi  •  Vol  •  12:00")
        self.btn_tray.setFixedHeight(40)
        self.btn_tray.setStyleSheet(
            """
            QPushButton {
                background: rgba(255,255,255,0.10);
                border: 1px solid rgba(255,255,255,0.20);
                border-radius: 14px;
                color: #f8fafc;
                padding: 0 14px;
                font-size: 12px;
                font-weight: 600;
            }
            QPushButton:hover { background: rgba(255,255,255,0.20); }
            """
        )
        self.btn_tray.clicked.connect(self.shell.toggle_control_center)

        self.root.addWidget(self.left_spacer, 1)
        self.root.addWidget(self.btn_start)
        self.root.addLayout(self.pinned_box)
        self.root.addStretch(1)
        self.root.addWidget(self.btn_tray)

        self.apply_config()

    def apply_config(self):
        geo = QApplication.primaryScreen().geometry()
        floating = bool(self.shell.cfg.get("taskbarFloating", True))
        centered = bool(self.shell.cfg.get("taskbarCentered", True))
        self.left_spacer.setVisible(centered)
        if floating:
            margin_x = 18
            h = 60
            self.setGeometry(geo.x() + margin_x, geo.y() + geo.height() - h - 12, geo.width() - margin_x * 2, h)
        else:
            h = 56
            self.setGeometry(geo.x(), geo.y() + geo.height() - h, geo.width(), h)
        enable_x11_blur(int(self.winId()))
        self.update()

    def refresh_clock(self):
        now = datetime.now()
        self.btn_tray.setText(f"Wi-Fi  •  🔊  •  {now.strftime('%H:%M  %m/%d/%Y')}")

    def paintEvent(self, event):
        p = QPainter(self)
        screen = QApplication.primaryScreen().geometry()
        floating = bool(self.shell.cfg.get("taskbarFloating", True))
        paint_liquid_glass_rect(
            p,
            QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5),
            self.shell.cfg,
            screen_geo=screen,
            global_pos=self.pos(),
            radius=20 if floating else 0,
        )


class AeroShell:
    def __init__(self):
        self.cfg = load_config()
        self.desktop = DesktopWindow(self)
        self.taskbar = LiquidTaskbar(self)
        self.start_menu = StartMenuPopup(self)
        self.control_center = ControlCenterPopup(self)

        self.desktop.show()
        self.taskbar.show()

        self.timer = QTimer()
        self.timer.timeout.connect(self._tick)
        self.timer.start(1000)
        self._tick()

    def _tick(self):
        self.desktop.refresh_telemetry()
        self.taskbar.refresh_clock()

    def reload(self):
        self.cfg = load_config()
        self.desktop.apply_config()
        self.taskbar.apply_config()
        self.start_menu.update()
        self.control_center.update()

    def update_cfg(self, patch: dict):
        self.cfg.update(patch)
        save_config(self.cfg)
        self.reload()

    def toggle_dark_mode(self):
        self.update_cfg({"darkMode": not self.cfg.get("darkMode", True)})

    def cycle_preset(self):
        names = list(PRESETS.keys())
        cur = self.cfg.get("preset", names[0])
        nxt = names[(names.index(cur) + 1) % len(names)] if cur in names else names[0]
        self.update_cfg(dict(PRESETS[nxt]))

    def toggle_start_menu(self):
        if self.start_menu.isVisible():
            self.start_menu.hide()
            return
        tb = self.taskbar.geometry()
        x = tb.x() + (tb.width() - self.start_menu.width()) // 2
        y = tb.y() - self.start_menu.height() - 12
        self.start_menu.move(x, y)
        self.start_menu.show()

    def toggle_control_center(self):
        if self.control_center.isVisible():
            self.control_center.hide()
            return
        tb = self.taskbar.geometry()
        x = tb.x() + tb.width() - self.control_center.width()
        y = tb.y() - self.control_center.height() - 12
        self.control_center.move(x, y)
        self.control_center.show()


def main():
    Path("/tmp/aeroos-shell.pid").write_text(str(os.getpid()), encoding="utf-8")
    app = QApplication(sys.argv)
    QIcon.setThemeName("Papirus-Dark")
    app.setApplicationName("AeroOS Liquid Shell")
    shell = AeroShell()

    signal.signal(signal.SIGUSR1, lambda _s, _f: QTimer.singleShot(0, shell.reload))
    signal.signal(signal.SIGUSR2, lambda _s, _f: QTimer.singleShot(0, shell.toggle_start_menu))
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
