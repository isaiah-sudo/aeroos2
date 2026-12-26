#!/usr/bin/env python3
"""AeroOS 2.5 — Windows 7 + iOS Liquid Glass Desktop Shell."""
import os
import signal
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import psutil
from PyQt6.QtCore import QPoint, QRectF, QSize, Qt, QTimer
from PyQt6.QtGui import QColor, QIcon, QPainter, QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QScrollArea,
    QSlider,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from desktop_apps import scan_applications
from glass_config import PRESETS, load_config, save_config
from glass_renderer import enable_x11_blur, paint_liquid_glass_rect
from icon_helper import get_icon, init_icon_theme
from tray_flyouts import CalendarClockFlyout, NetworkFlyout, VolumeFlyout
from x11_windows import activate_window, close_window, list_open_windows, maximize_window, show_desktop


PINNED_BAR = [
    ("Firefox", "firefox-esr", ["firefox-esr"]),
    ("Computer", "system-file-manager", ["pcmanfm-qt"]),
    ("Aero Store", "system-software-install", ["aeroos-store"]),
    ("Terminal", "utilities-terminal", ["qterminal"]),
    ("VLC Player", "vlc", ["vlc"]),
    ("Control Panel", "preferences-system", ["aeroos-settings"]),
]

START_LEFT_APPS = [
    ("Mozilla Firefox", "Browse the web", "firefox-esr", ["firefox-esr"]),
    ("File Explorer", "Browse files & Computer", "system-file-manager", ["pcmanfm-qt"]),
    ("Aero Store (APT)", "Install 60,000+ Debian apps", "system-software-install", ["aeroos-store"]),
    ("VLC Media Player", "Play videos & music", "vlc", ["vlc"]),
    ("Command Terminal", "Debian bash & apt CLI", "utilities-terminal", ["qterminal"]),
    ("Notepad", "Quick text & code editor", "accessories-text-editor", ["featherpad"]),
    ("Calculator", "Standard & scientific math", "accessories-calculator", ["galculator"]),
    ("Photo Viewer", "View images & screenshots", "image-x-generic", ["lximage-qt"]),
    ("Install AeroOS", "Install OS to hard drive", "drive-harddisk", ["aeroos-installer"]),
]


def launch_cmd(cmd: list[str]) -> None:
    try:
        subprocess.Popen(cmd, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


class GlassCard(QWidget):
    def __init__(self, cfg_getter, radius=18, opacity=None, parent=None):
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
    """Windows 7 Desktop: Wallpaper, Crisp Icons, Right-Click Menu & Glass Gadgets."""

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

        root = QHBoxLayout(self)
        root.setContentsMargins(28, 28, 28, 72)

        # Left column: Windows 7 Desktop Icons
        left_col = QVBoxLayout()
        left_col.setSpacing(12)
        desktop_items = [
            ("Computer", "computer", ["pcmanfm-qt"]),
            ("Mozilla\nFirefox", "firefox-esr", ["firefox-esr"]),
            ("Aero Store", "system-software-install", ["aeroos-store"]),
            ("Control\nPanel", "preferences-system", ["aeroos-settings"]),
            ("Install\nAeroOS 2", "drive-harddisk", ["aeroos-installer"]),
        ]
        for label, icon_name, cmd in desktop_items:
            btn = QToolButton()
            btn.setText(label)
            btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            btn.setIcon(get_icon(icon_name))
            btn.setIconSize(QSize(46, 46))
            btn.setFixedSize(96, 94)
            btn.setStyleSheet(
                """
                QToolButton {
                    background: rgba(255,255,255,0.03);
                    border: 1px solid transparent;
                    border-radius: 10px;
                    color: #ffffff;
                    font-size: 11px;
                    font-weight: 600;
                    padding: 6px 2px;
                }
                QToolButton:hover {
                    background: rgba(147,197,253,0.22);
                    border: 1px solid rgba(255,255,255,0.45);
                }
                """
            )
            btn.clicked.connect(lambda _=False, c=cmd: launch_cmd(c))
            left_col.addWidget(btn)
        left_col.addStretch()
        root.addLayout(left_col)
        root.addStretch()

        # Right column: Windows 7 Liquid Glass Gadgets
        self.widget_col = QVBoxLayout()
        self.widget_col.setSpacing(14)

        self.clock_card = GlassCard(lambda: self.shell.cfg, radius=20, opacity=0.45)
        self.clock_card.setFixedSize(260, 118)
        cl = QVBoxLayout(self.clock_card)
        cl.setContentsMargins(18, 14, 18, 14)
        self.lbl_big_time = QLabel("12:00")
        self.lbl_big_time.setStyleSheet("color: #ffffff; font-size: 38px; font-weight: 700; background: transparent;")
        self.lbl_big_date = QLabel("Saturday, Dec 26")
        self.lbl_big_date.setStyleSheet("color: rgba(235,245,255,0.88); font-size: 13px; font-weight: 500; background: transparent;")
        cl.addWidget(self.lbl_big_time)
        cl.addWidget(self.lbl_big_date)
        self.widget_col.addWidget(self.clock_card)

        self.sys_card = GlassCard(lambda: self.shell.cfg, radius=20, opacity=0.48)
        self.sys_card.setFixedSize(260, 108)
        sl = QVBoxLayout(self.sys_card)
        sl.setContentsMargins(18, 14, 18, 14)
        title = QLabel("SYSTEM METER")
        title.setStyleSheet("color: #7dd3fc; font-size: 11px; font-weight: 700; letter-spacing: 1px; background: transparent;")
        self.lbl_cpu = QLabel("CPU: 4%   •   RAM: 1.2 GB")
        self.lbl_cpu.setStyleSheet("color: #f8fafc; font-size: 13px; font-weight: 600; background: transparent;")
        self.lbl_glass = QLabel("Theme: Crystal Aurora")
        self.lbl_glass.setStyleSheet("color: rgba(226,232,240,0.82); font-size: 12px; background: transparent;")
        sl.addWidget(title)
        sl.addWidget(self.lbl_cpu)
        sl.addWidget(self.lbl_glass)
        self.widget_col.addWidget(self.sys_card)
        self.widget_col.addStretch()

        root.addLayout(self.widget_col)
        self.apply_config()

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        menu.setStyleSheet(
            "QMenu { background: rgba(15,23,42,0.92); color: #f8fafc; border: 1px solid rgba(255,255,255,0.25); border-radius: 10px; padding: 6px; }"
            "QMenu::item { padding: 7px 18px; border-radius: 6px; }"
            "QMenu::item:selected { background: rgba(59,130,246,0.55); }"
        )
        menu.addAction("Refresh Desktop", self.apply_config)
        menu.addAction("New Folder on Desktop", lambda: (Path.home() / "Desktop" / "New Folder").mkdir(parents=True, exist_ok=True))
        menu.addAction("Open Terminal Here", lambda: launch_cmd(["qterminal"]))
        menu.addSeparator()
        menu.addAction("Personalize (Liquid Glass)", lambda: launch_cmd(["aeroos-settings"]))
        menu.exec(event.globalPos())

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
        self.lbl_glass.setText(f"Theme: {self.shell.cfg.get('preset', 'Custom')}")
        self.update()

    def refresh_telemetry(self):
        now = datetime.now()
        self.lbl_big_time.setText(now.strftime("%I:%M %p").lstrip("0"))
        self.lbl_big_date.setText(now.strftime("%A, %b %d"))
        cpu = psutil.cpu_percent(interval=None)
        mem = psutil.virtual_memory()
        self.lbl_cpu.setText(f"CPU: {cpu:.0f}%   •   RAM: {mem.used / (1024**3):.1f} GB")

    def paintEvent(self, event):
        p = QPainter(self)
        if not self._pixmap.isNull():
            p.drawPixmap(0, 0, self._pixmap)
        else:
            p.fillRect(self.rect(), QColor(14, 22, 44))


class Win7StartMenu(QWidget):
    """Authentic Two-Column Windows 7 Liquid Glass Start Menu."""

    def __init__(self, shell):
        super().__init__()
        self.shell = shell
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Popup
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(490, 560)
        self.showing_all = False

        outer = QHBoxLayout(self)
        outer.setContentsMargins(12, 12, 12, 12)
        outer.setSpacing(10)

        # LEFT PANE: Frosted Pearl App List + All Programs + Search
        left_frame = QFrame()
        left_frame.setStyleSheet("QFrame { background: rgba(245,250,255,0.88); border-radius: 12px; }")
        left = QVBoxLayout(left_frame)
        left.setContentsMargins(10, 10, 10, 10)
        left.setSpacing(4)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setStyleSheet("background: transparent;")
        self.list_container = QWidget()
        self.list_layout = QVBoxLayout(self.list_container)
        self.list_layout.setContentsMargins(0, 0, 0, 0)
        self.list_layout.setSpacing(3)
        self.scroll.setWidget(self.list_container)
        left.addWidget(self.scroll, 1)

        self.btn_all = QPushButton("▸  All Programs")
        self.btn_all.setStyleSheet(
            "QPushButton { text-align: left; padding: 7px 10px; background: rgba(15,23,42,0.06); border-radius: 8px; color: #0f172a; font-weight: 700; font-size: 12px; }"
            "QPushButton:hover { background: rgba(59,130,246,0.20); }"
        )
        self.btn_all.clicked.connect(self._toggle_all_programs)
        left.addWidget(self.btn_all)

        self.search = QLineEdit()
        self.search.setPlaceholderText("Search programs and files...")
        self.search.setStyleSheet(
            "QLineEdit { background: #ffffff; border: 1px solid #94a3b8; border-radius: 8px; color: #0f172a; padding: 7px 10px; font-size: 12px; }"
        )
        self.search.textChanged.connect(self._populate_left)
        left.addWidget(self.search)

        # RIGHT PANE: Deep Smoked Glass Places & Power
        right = QVBoxLayout()
        right.setContentsMargins(4, 6, 4, 4)
        right.setSpacing(4)

        user = os.environ.get("USER", "AeroUser")
        u_btn = QPushButton(f"  {user}")
        u_btn.setIcon(get_icon("user-info"))
        u_btn.setIconSize(QSize(32, 32))
        u_btn.setStyleSheet("QPushButton { text-align: left; color: #ffffff; font-size: 14px; font-weight: 700; padding: 8px; background: rgba(255,255,255,0.10); border-radius: 10px; border: 1px solid rgba(255,255,255,0.22); }")
        right.addWidget(u_btn)

        places = [
            ("Documents", "folder-documents", ["pcmanfm-qt", str(Path.home() / "Documents")]),
            ("Pictures", "folder-pictures", ["pcmanfm-qt", str(Path.home() / "Pictures")]),
            ("Music", "folder-music", ["pcmanfm-qt", str(Path.home() / "Music")]),
            ("Downloads", "folder-downloads", ["pcmanfm-qt", str(Path.home() / "Downloads")]),
            ("Computer", "computer", ["pcmanfm-qt"]),
            ("Control Panel", "preferences-system", ["aeroos-settings"]),
            ("Aero Store (APT)", "system-software-install", ["aeroos-store"]),
            ("Task Manager", "utilities-system-monitor", ["aeroos-monitor"]),
        ]
        for label, icon_name, cmd in places:
            b = QPushButton(f"  {label}")
            b.setIcon(get_icon(icon_name))
            b.setIconSize(QSize(20, 20))
            b.setStyleSheet(
                "QPushButton { text-align: left; padding: 7px 10px; color: #f1f5f9; font-size: 12px; font-weight: 600; background: transparent; border-radius: 8px; }"
                "QPushButton:hover { background: rgba(255,255,255,0.16); border: 1px solid rgba(255,255,255,0.22); }"
            )
            b.clicked.connect(lambda _=False, c=cmd: (self.hide(), launch_cmd(c)))
            right.addWidget(b)

        right.addStretch()

        # Windows 7 Shut down button
        pwr_row = QHBoxLayout()
        btn_shut = QPushButton("Shut down")
        btn_shut.setStyleSheet(
            "QPushButton { background: rgba(255,255,255,0.16); border: 1px solid rgba(255,255,255,0.32); border-radius: 8px; color: #ffffff; padding: 7px 14px; font-weight: 700; font-size: 12px; }"
            "QPushButton:hover { background: rgba(239,68,68,0.65); }"
        )
        btn_shut.clicked.connect(lambda: launch_cmd(["systemctl", "poweroff"]))
        btn_reb = QPushButton("↻")
        btn_reb.setToolTip("Restart")
        btn_reb.setFixedWidth(34)
        btn_reb.setStyleSheet(btn_shut.styleSheet())
        btn_reb.clicked.connect(lambda: launch_cmd(["systemctl", "reboot"]))
        pwr_row.addWidget(btn_shut, 1)
        pwr_row.addWidget(btn_reb)
        right.addLayout(pwr_row)

        outer.addWidget(left_frame, 3)
        outer.addLayout(right, 2)
        self._populate_left("")

    def _toggle_all_programs(self):
        self.showing_all = not self.showing_all
        self.btn_all.setText("◂  Back" if self.showing_all else "▸  All Programs")
        self._populate_left(self.search.text())

    def _populate_left(self, query: str):
        while self.list_layout.count():
            item = self.list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        q = query.strip().lower()
        if q or self.showing_all:
            items = [(a["name"], a["comment"], a["icon"], a["cmd"]) for a in scan_applications() if not q or q in a["name"].lower() or q in a["comment"].lower()]
        else:
            items = START_LEFT_APPS

        for name, _sub, icon_name, cmd in items[:30]:
            b = QPushButton(f"  {name}")
            b.setIcon(get_icon(icon_name))
            b.setIconSize(QSize(28, 28))
            b.setStyleSheet(
                "QPushButton { text-align: left; padding: 6px 8px; color: #0f172a; font-size: 12px; font-weight: 600; background: transparent; border-radius: 8px; }"
                "QPushButton:hover { background: rgba(59,130,246,0.22); }"
            )
            b.clicked.connect(lambda _=False, c=cmd: (self.hide(), launch_cmd(c)))
            self.list_layout.addWidget(b)
        self.list_layout.addStretch()

    def showEvent(self, event):
        enable_x11_blur(int(self.winId()))
        super().showEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        screen = QApplication.primaryScreen().geometry()
        paint_liquid_glass_rect(p, QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), self.shell.cfg, screen_geo=screen, global_pos=self.pos(), radius=16, opacity_override=0.76)


class Win7Superbar(QWidget):
    """Windows 7/10 Unified Liquid Glass Superbar: Combined Pinned/Running, Right-Click Pin/Close, & Tray Flyouts."""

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

        root = QHBoxLayout(self)
        root.setContentsMargins(10, 4, 0, 4)
        root.setSpacing(6)

        # Iconic Windows 7 Start Orb
        self.btn_start = QPushButton()
        self.btn_start.setIcon(get_icon("aero-start-orb"))
        self.btn_start.setIconSize(QSize(42, 42))
        self.btn_start.setFixedSize(44, 44)
        self.btn_start.setStyleSheet("QPushButton { background: transparent; border: none; border-radius: 22px; } QPushButton:hover { background: rgba(255,255,255,0.18); }")
        self.btn_start.clicked.connect(self.shell.toggle_start_menu)
        root.addWidget(self.btn_start)

        # Unified Pinned + Running Apps Container
        self.apps_box = QHBoxLayout()
        self.apps_box.setSpacing(5)
        root.addLayout(self.apps_box)
        root.addStretch(1)

        # System Tray: Network, Volume, Clock (opens anchored Liquid Glass Flyouts!)
        btn_net = QPushButton()
        btn_net.setToolTip("Network & Internet")
        btn_net.setIcon(get_icon("network-wired"))
        btn_net.setIconSize(QSize(18, 18))
        btn_net.setFixedSize(30, 34)
        btn_net.setStyleSheet("QPushButton { background: transparent; border: none; border-radius: 6px; } QPushButton:hover { background: rgba(255,255,255,0.18); }")
        btn_net.clicked.connect(self.shell.net_flyout.refresh_and_show)
        root.addWidget(btn_net)

        btn_vol = QPushButton()
        btn_vol.setToolTip("Speakers / Volume")
        btn_vol.setIcon(get_icon("audio-volume-high"))
        btn_vol.setIconSize(QSize(18, 18))
        btn_vol.setFixedSize(30, 34)
        btn_vol.setStyleSheet(btn_net.styleSheet())
        btn_vol.clicked.connect(self.shell.vol_flyout.refresh_and_show)
        root.addWidget(btn_vol)

        self.btn_clock = QPushButton("12:00 PM\n12/26/2026")
        self.btn_clock.setStyleSheet("QPushButton { color: #ffffff; font-size: 11px; font-weight: 600; padding: 2px 8px; background: transparent; border: none; border-radius: 6px; } QPushButton:hover { background: rgba(255,255,255,0.16); }")
        self.btn_clock.clicked.connect(self.shell.cal_flyout.show_above_tray)
        root.addWidget(self.btn_clock)

        # Classic Windows 7 Show Desktop Sliver
        btn_peek = QPushButton()
        btn_peek.setToolTip("Show Desktop")
        btn_peek.setFixedSize(12, 48)
        btn_peek.setStyleSheet("QPushButton { background: rgba(255,255,255,0.14); border-left: 1px solid rgba(255,255,255,0.35); border-radius: 0px; } QPushButton:hover { background: rgba(255,255,255,0.32); }")
        btn_peek.clicked.connect(show_desktop)
        root.addWidget(btn_peek)

        self.apply_config()

    def apply_config(self):
        geo = QApplication.primaryScreen().geometry()
        self.setGeometry(geo.x(), geo.y() + geo.height() - 50, geo.width(), 50)
        enable_x11_blur(int(self.winId()))
        self.update()

    def _pinned_list(self) -> list[dict]:
        pinned = self.shell.cfg.get("pinnedApps")
        if isinstance(pinned, list) and pinned:
            return pinned
        return [
            {"name": "Firefox", "icon": "firefox-esr", "cmd": ["firefox-esr"], "match": "firefox"},
            {"name": "Computer", "icon": "system-file-manager", "cmd": ["pcmanfm-qt"], "match": "pcmanfm"},
            {"name": "Aero Store", "icon": "system-software-install", "cmd": ["aeroos-store"], "match": "aero_store"},
            {"name": "Terminal", "icon": "utilities-terminal", "cmd": ["qterminal"], "match": "qterminal"},
            {"name": "VLC Player", "icon": "vlc", "cmd": ["vlc"], "match": "vlc"},
            {"name": "Control Panel", "icon": "preferences-system", "cmd": ["aeroos-settings"], "match": "settings_studio"},
        ]

    def _show_item_menu(self, pos, app_info: dict, wid: str | None, is_pinned: bool):
        menu = QMenu(self)
        menu.setStyleSheet(
            "QMenu { background: rgba(15,23,42,0.94); color: #f8fafc; border: 1px solid rgba(255,255,255,0.25); border-radius: 10px; padding: 6px; }"
            "QMenu::item { padding: 7px 18px; border-radius: 6px; }"
            "QMenu::item:selected { background: rgba(59,130,246,0.55); }"
        )
        menu.addAction(f"Open {app_info['name']}", lambda: launch_cmd(app_info["cmd"]))
        if is_pinned:
            menu.addAction("Unpin from taskbar", lambda: self.shell.unpin_app(app_info["name"]))
        else:
            menu.addAction("Pin to taskbar", lambda: self.shell.pin_app(app_info))
        if wid:
            menu.addSeparator()
            menu.addAction("Maximize", lambda: maximize_window(wid))
            menu.addAction("✕  Close window", lambda: close_window(wid))
        menu.exec(pos)

    def refresh_windows_and_clock(self):
        now = datetime.now()
        self.btn_clock.setText(now.strftime("%I:%M %p\n%m/%d/%Y").lstrip("0"))

        while self.apps_box.count():
            it = self.apps_box.takeAt(0)
            if it.widget():
                it.widget().deleteLater()

        open_wins = list_open_windows()
        matched_wids = set()

        # 1. Pinned apps (illuminated if running, clean icon if idle)
        for app in self._pinned_list():
            match_key = app.get("match", app["name"]).lower()
            w = next((win for win in open_wins if match_key in win["class"] or match_key in win["title"].lower()), None)
            if w:
                matched_wids.add(w["id"])
            b = QPushButton()
            b.setToolTip(w["title"] if w else app["name"])
            b.setIcon(get_icon(app["icon"]))
            b.setIconSize(QSize(26, 26))
            b.setFixedSize(46, 40)
            if w:
                b.setStyleSheet(
                    "QPushButton { background: rgba(59,130,246,0.34); border: 1px solid rgba(165,225,255,0.65); border-bottom: 3px solid #38bdf8; border-radius: 8px; }"
                    "QPushButton:hover { background: rgba(59,130,246,0.52); }"
                )
                b.clicked.connect(lambda _=False, wid=w["id"]: activate_window(wid))
            else:
                b.setStyleSheet(
                    "QPushButton { background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.14); border-radius: 8px; }"
                    "QPushButton:hover { background: rgba(255,255,255,0.22); border-color: rgba(165,225,255,0.65); }"
                )
                b.clicked.connect(lambda _=False, c=app["cmd"]: launch_cmd(c))
            b.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            b.customContextMenuRequested.connect(lambda pt, btn=b, a=app, wid=(w["id"] if w else None): self._show_item_menu(btn.mapToGlobal(pt), a, wid, True))
            self.apps_box.addWidget(b)

        # 2. Unpinned running windows
        for w in open_wins:
            if w["id"] in matched_wids:
                continue
            app_info = {"name": w["title"][:20], "icon": w["class"], "cmd": [w["class"]], "match": w["class"]}
            b = QPushButton(w["title"][:16])
            b.setIcon(get_icon(w["class"]))
            b.setIconSize(QSize(18, 18))
            b.setFixedHeight(38)
            b.setStyleSheet(
                "QPushButton { background: rgba(59,130,246,0.28); border: 1px solid rgba(165,225,255,0.55); border-bottom: 3px solid #38bdf8; border-radius: 8px; color: #ffffff; padding: 0 10px; font-size: 11px; font-weight: 600; }"
                "QPushButton:hover { background: rgba(59,130,246,0.48); }"
            )
            b.clicked.connect(lambda _=False, wid=w["id"]: activate_window(wid))
            b.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            b.customContextMenuRequested.connect(lambda pt, btn=b, a=app_info, wid=w["id"]: self._show_item_menu(btn.mapToGlobal(pt), a, wid, False))
            self.apps_box.addWidget(b)

    def paintEvent(self, event):
        p = QPainter(self)
        screen = QApplication.primaryScreen().geometry()
        paint_liquid_glass_rect(p, QRectF(self.rect()), self.shell.cfg, screen_geo=screen, global_pos=self.pos(), radius=0, opacity_override=0.68)


class AeroShell:
    def __init__(self):
        self.cfg = load_config()
        self.net_flyout = NetworkFlyout(self)
        self.vol_flyout = VolumeFlyout(self)
        self.cal_flyout = CalendarClockFlyout(self)
        self.desktop = DesktopWindow(self)
        self.superbar = Win7Superbar(self)
        self.start_menu = Win7StartMenu(self)

        self.desktop.show()
        self.superbar.show()

        self.timer = QTimer()
        self.timer.timeout.connect(self._tick)
        self.timer.start(1000)
        self._tick()

    def _tick(self):
        self.desktop.refresh_telemetry()
        self.superbar.refresh_windows_and_clock()

    def pin_app(self, app_info: dict):
        pinned = list(self.superbar._pinned_list())
        if not any(a["name"] == app_info["name"] for a in pinned):
            pinned.append(app_info)
        self.cfg["pinnedApps"] = pinned
        save_config(self.cfg)
        self.superbar.refresh_windows_and_clock()

    def unpin_app(self, name: str):
        pinned = [a for a in self.superbar._pinned_list() if a["name"] != name]
        self.cfg["pinnedApps"] = pinned
        save_config(self.cfg)
        self.superbar.refresh_windows_and_clock()

    def reload(self):
        self.cfg = load_config()
        self.desktop.apply_config()
        self.superbar.apply_config()
        self.start_menu.update()

    def toggle_start_menu(self):
        if self.start_menu.isVisible():
            self.start_menu.hide()
            return
        tb = self.superbar.geometry()
        self.start_menu.move(6, tb.y() - self.start_menu.height() - 4)
        self.start_menu.show()


def main():
    Path("/tmp/aeroos-shell.pid").write_text(str(os.getpid()), encoding="utf-8")
    app = QApplication(sys.argv)
    init_icon_theme()
    app.setApplicationName("AeroOS Liquid Shell")
    shell = AeroShell()

    signal.signal(signal.SIGUSR1, lambda _s, _f: QTimer.singleShot(0, shell.reload))
    signal.signal(signal.SIGUSR2, lambda _s, _f: QTimer.singleShot(0, shell.toggle_start_menu))
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
