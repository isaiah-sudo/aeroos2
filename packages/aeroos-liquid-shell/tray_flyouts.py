"""Windows 10-modeled Liquid Glass System Tray Flyout Popups (Network, Volume, Clock/Calendar)."""
import calendar
import json
import re
import subprocess
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import QRectF, QSize, Qt, QTimer
from PyQt6.QtGui import QPainter
from PyQt6.QtWidgets import (
    QApplication,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from glass_renderer import enable_x11_blur, paint_liquid_glass_rect
from icon_helper import get_icon


class BaseTrayFlyout(QWidget):
    def __init__(self, shell, width: int, height: int):
        super().__init__()
        self.shell = shell
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Popup
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(width, height)

    def show_above_tray(self):
        screen = QApplication.primaryScreen().geometry()
        x = screen.x() + screen.width() - self.width() - 8
        y = screen.y() + screen.height() - 50 - self.height() - 6
        self.move(x, y)
        self.show()

    def showEvent(self, event):
        enable_x11_blur(int(self.winId()))
        super().showEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        screen = QApplication.primaryScreen().geometry()
        paint_liquid_glass_rect(
            p,
            QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5),
            self.shell.cfg,
            screen_geo=screen,
            global_pos=self.pos(),
            radius=14,
            opacity_override=0.84,
        )


class NetworkFlyout(BaseTrayFlyout):
    """Windows 10-modeled Liquid Glass Network / Wi-Fi Flyout."""

    def __init__(self, shell):
        super().__init__(shell, 360, 440)
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 16)
        root.setSpacing(12)

        # Active connection header
        top = QHBoxLayout()
        ic = QLabel()
        ic.setPixmap(get_icon("network-wired").pixmap(28, 28))
        self.lbl_conn = QLabel("Wired connection 1\nConnected")
        self.lbl_conn.setStyleSheet("color: #f8fafc; font-size: 13px; font-weight: 600; background: transparent;")
        top.addWidget(ic)
        top.addWidget(self.lbl_conn, 1)
        root.addLayout(top)

        line = QWidget()
        line.setFixedHeight(1)
        line.setStyleSheet("background: rgba(255,255,255,0.16);")
        root.addWidget(line)

        self.wifi_list = QVBoxLayout()
        self.wifi_list.setSpacing(6)
        self.lbl_wifi_status = QLabel("No Wi-Fi networks found")
        self.lbl_wifi_status.setStyleSheet("color: #94a3b8; font-size: 13px; padding: 12px 4px; background: transparent;")
        self.wifi_list.addWidget(self.lbl_wifi_status)
        root.addLayout(self.wifi_list)
        root.addStretch()

        # Advanced settings link
        btn_adv = QPushButton("Network & Internet settings")
        btn_adv.setStyleSheet(
            "QPushButton { text-align: left; color: #38bdf8; font-size: 13px; font-weight: 600; background: transparent; border: none; padding: 2px 0; }"
            "QPushButton:hover { color: #7dd3fc; text-decoration: underline; }"
        )
        btn_adv.clicked.connect(lambda: (self.hide(), subprocess.Popen(["nm-connection-editor"])))
        sub = QLabel("Change settings, such as making a connection metered.")
        sub.setStyleSheet("color: #94a3b8; font-size: 11px; background: transparent;")
        root.addWidget(btn_adv)
        root.addWidget(sub)

        # Bottom 3 quick-action tiles (Wi-Fi, Airplane mode, Mobile hotspot)
        tiles = QHBoxLayout()
        tiles.setSpacing(8)
        self.btn_wifi = self._tile("Wi-Fi", True, self._toggle_wifi)
        self.btn_air = self._tile("Airplane\nmode", False, None)
        self.btn_hot = self._tile("Mobile\nhotspot", False, None)
        for b in (self.btn_wifi, self.btn_air, self.btn_hot):
            tiles.addWidget(b)
        root.addLayout(tiles)

    def _tile(self, text, active, cb):
        b = QPushButton(text)
        b.setFixedHeight(64)
        bg = "rgba(59,130,246,0.65)" if active else "rgba(255,255,255,0.10)"
        b.setStyleSheet(
            f"QPushButton {{ background: {bg}; border: 1px solid rgba(255,255,255,0.22); border-radius: 10px; color: #ffffff; font-size: 12px; font-weight: 600; }}"
            "QPushButton:hover { background: rgba(59,130,246,0.80); }"
        )
        if cb:
            b.clicked.connect(cb)
        return b

    def _toggle_wifi(self):
        subprocess.Popen(["nmcli", "radio", "wifi", "on"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def refresh_and_show(self):
        try:
            out = subprocess.check_output(["nmcli", "-t", "-f", "NAME,STATE", "connection", "show", "--active"], text=True, stderr=subprocess.DEVNULL)
            lines = [l for l in out.splitlines() if l.strip()]
            if lines:
                name = lines[0].split(":")[0]
                self.lbl_conn.setText(f"{name}\nConnected")
        except Exception:
            pass
        self.show_above_tray()


class VolumeFlyout(BaseTrayFlyout):
    """Windows 10-modeled Liquid Glass Sound / Volume Flyout."""

    def __init__(self, shell):
        super().__init__(shell, 360, 128)
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 14, 18, 16)
        root.setSpacing(12)

        top = QHBoxLayout()
        lbl_dev = QLabel("Speakers (Built-in Audio)")
        lbl_dev.setStyleSheet("color: #f8fafc; font-size: 13px; font-weight: 600; background: transparent;")
        btn_mix = QPushButton("Mixer ⚙")
        btn_mix.setStyleSheet("QPushButton { color: #38bdf8; background: transparent; border: none; font-size: 12px; font-weight: 600; } QPushButton:hover { color: #7dd3fc; }")
        btn_mix.clicked.connect(lambda: (self.hide(), subprocess.Popen(["pavucontrol-qt"])))
        top.addWidget(lbl_dev, 1)
        top.addWidget(btn_mix)
        root.addLayout(top)

        row = QHBoxLayout()
        row.setSpacing(12)
        self.btn_mute = QPushButton()
        self.btn_mute.setIcon(get_icon("audio-volume-high"))
        self.btn_mute.setIconSize(QSize(24, 24))
        self.btn_mute.setFixedSize(34, 34)
        self.btn_mute.setStyleSheet("QPushButton { background: transparent; border: none; border-radius: 8px; } QPushButton:hover { background: rgba(255,255,255,0.14); }")
        self.btn_mute.clicked.connect(self._toggle_mute)

        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, 100)
        self.slider.setValue(80)
        self.slider.setStyleSheet(
            "QSlider::groove:horizontal { height: 4px; background: rgba(255,255,255,0.22); border-radius: 2px; }"
            "QSlider::sub-page:horizontal { background: #38bdf8; border-radius: 2px; }"
            "QSlider::handle:horizontal { width: 10px; height: 22px; margin: -9px 0; background: #38bdf8; border-radius: 4px; }"
        )
        self.slider.valueChanged.connect(self._set_volume)

        self.lbl_val = QLabel("80")
        self.lbl_val.setFixedWidth(38)
        self.lbl_val.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.lbl_val.setStyleSheet("color: #ffffff; font-size: 20px; font-weight: 600; background: transparent;")

        row.addWidget(self.btn_mute)
        row.addWidget(self.slider, 1)
        row.addWidget(self.lbl_val)
        root.addLayout(row)

    def _set_volume(self, val: int):
        self.lbl_val.setText(str(val))
        subprocess.Popen(["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{val}%"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def _toggle_mute(self):
        subprocess.Popen(["pactl", "set-sink-mute", "@DEFAULT_SINK@", "toggle"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def refresh_and_show(self):
        try:
            out = subprocess.check_output(["pactl", "get-sink-volume", "@DEFAULT_SINK@"], text=True, stderr=subprocess.DEVNULL)
            m = re.search(r"(\d+)%", out)
            if m:
                v = min(100, int(m.group(1)))
                self.slider.blockSignals(True)
                self.slider.setValue(v)
                self.slider.blockSignals(False)
                self.lbl_val.setText(str(v))
        except Exception:
            pass
        self.show_above_tray()


class CalendarClockFlyout(BaseTrayFlyout):
    """Windows 10-modeled Liquid Glass Live Clock & Monthly Calendar Flyout."""

    def __init__(self, shell):
        super().__init__(shell, 360, 500)
        now = datetime.now()
        self.view_year = now.year
        self.view_month = now.month

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(12)

        self.lbl_time = QLabel(now.strftime("%I:%M:%S %p").lstrip("0"))
        self.lbl_time.setStyleSheet("color: #ffffff; font-size: 36px; font-weight: 300; background: transparent;")
        self.lbl_date = QLabel(now.strftime("%A, %B %d, %Y"))
        self.lbl_date.setStyleSheet("color: #7dd3fc; font-size: 13px; font-weight: 600; background: transparent;")
        root.addWidget(self.lbl_time)
        root.addWidget(self.lbl_date)

        line = QWidget()
        line.setFixedHeight(1)
        line.setStyleSheet("background: rgba(255,255,255,0.16);")
        root.addWidget(line)

        # Month navigation
        nav = QHBoxLayout()
        self.lbl_month = QLabel(now.strftime("%B %Y"))
        self.lbl_month.setStyleSheet("color: #f8fafc; font-size: 14px; font-weight: 600; background: transparent;")
        btn_prev = QPushButton("⌃")
        btn_next = QPushButton("⌄")
        for b in (btn_prev, btn_next):
            b.setFixedSize(28, 28)
            b.setStyleSheet("QPushButton { color: #cbd5e1; background: transparent; border: none; font-size: 14px; } QPushButton:hover { background: rgba(255,255,255,0.14); border-radius: 6px; }")
        btn_prev.clicked.connect(lambda: self._shift_month(-1))
        btn_next.clicked.connect(lambda: self._shift_month(1))
        nav.addWidget(self.lbl_month, 1)
        nav.addWidget(btn_prev)
        nav.addWidget(btn_next)
        root.addLayout(nav)

        self.cal_grid = QGridLayout()
        self.cal_grid.setSpacing(4)
        root.addLayout(self.cal_grid)

        line2 = QWidget()
        line2.setFixedHeight(1)
        line2.setStyleSheet("background: rgba(255,255,255,0.16);")
        root.addWidget(line2)

        lbl_today = QLabel("Today — Quick Note")
        lbl_today.setStyleSheet("color: #f8fafc; font-size: 13px; font-weight: 600; background: transparent;")
        self.note_input = QLineEdit()
        self.note_input.setPlaceholderText("Add a quick reminder for today...")
        self.note_input.setStyleSheet("background: rgba(255,255,255,0.10); border: 1px solid rgba(255,255,255,0.22); border-radius: 8px; color: #ffffff; padding: 8px;")
        root.addWidget(lbl_today)
        root.addWidget(self.note_input)
        root.addStretch()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(1000)
        self._render_calendar()

    def _tick(self):
        if self.isVisible():
            now = datetime.now()
            self.lbl_time.setText(now.strftime("%I:%M:%S %p").lstrip("0"))
            self.lbl_date.setText(now.strftime("%A, %B %d, %Y"))

    def _shift_month(self, delta: int):
        m = self.view_month + delta
        if m < 1:
            self.view_month, self.view_year = 12, self.view_year - 1
        elif m > 12:
            self.view_month, self.view_year = 1, self.view_year + 1
        else:
            self.view_month = m
        self._render_calendar()

    def _render_calendar(self):
        while self.cal_grid.count():
            it = self.cal_grid.takeAt(0)
            if it.widget():
                it.widget().deleteLater()

        self.lbl_month.setText(f"{calendar.month_name[self.view_month]} {self.view_year}")
        for col, dname in enumerate(["Su", "Mo", "Tu", "We", "Th", "Fr", "Sa"]):
            l = QLabel(dname)
            l.setAlignment(Qt.AlignmentFlag.AlignCenter)
            l.setStyleSheet("color: #cbd5e1; font-size: 12px; font-weight: 600; background: transparent;")
            self.cal_grid.addWidget(l, 0, col)

        cal = calendar.Calendar(firstweekday=6)
        today = datetime.now()
        row = 1
        col = 0
        for day in cal.itermonthdays(self.view_year, self.view_month):
            if day == 0:
                l = QLabel("")
            else:
                is_today = (day == today.day and self.view_month == today.month and self.view_year == today.year)
                l = QLabel(str(day))
                l.setAlignment(Qt.AlignmentFlag.AlignCenter)
                l.setFixedSize(38, 34)
                if is_today:
                    l.setStyleSheet("background: rgba(56,189,248,0.45); border: 2px solid #38bdf8; border-radius: 8px; color: #ffffff; font-weight: 700;")
                else:
                    l.setStyleSheet("color: #f1f5f9; font-size: 12px; background: transparent;")
            self.cal_grid.addWidget(l, row, col)
            col += 1
            if col > 6:
                col = 0
                row += 1
