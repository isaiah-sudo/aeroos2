#!/usr/bin/env python3
"""AeroOS 2 First-Boot Out-Of-Box Experience (OOBE)."""
import json
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import Qt, QRectF
from PyQt6.QtGui import QPainter
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

sys.path.insert(0, "/opt/aeroos/shell")
try:
    from glass_config import PRESETS, load_config
    from glass_renderer import enable_x11_blur, paint_liquid_glass_rect
except Exception:
    PRESETS = {"Crystal Aurora": {"preset": "Crystal Aurora"}}
    def load_config():
        return {"tintColor": "#16223c", "glassOpacity": 0.65, "blurRadius": 28, "cornerRadius": 20, "rimIntensity": 0.72}
    def enable_x11_blur(_):
        pass
    def paint_liquid_glass_rect(*_a, **_kw):
        pass


class OOBEWindow(QWidget):
    def __init__(self, demo=False):
        super().__init__()
        self.demo = demo
        self.cfg = load_config()
        self.setWindowTitle("Welcome to AeroOS 2")
        self.resize(860, 580)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        root = QVBoxLayout(self)
        root.setContentsMargins(36, 32, 36, 32)
        root.setSpacing(18)

        self.stack = QStackedWidget()
        self.stack.addWidget(self._page_welcome())
        self.stack.addWidget(self._page_account())
        self.stack.addWidget(self._page_glass())
        self.stack.addWidget(self._page_ready())
        root.addWidget(self.stack, 1)

    def _btn(self, text, primary=True):
        b = QPushButton(text)
        bg = "#3b82f6" if primary else "rgba(255,255,255,0.12)"
        b.setStyleSheet(f"QPushButton {{ background: {bg}; border: 1px solid rgba(255,255,255,0.28); border-radius: 14px; color: #fff; padding: 10px 22px; font-weight: 700; }}")
        return b

    def _page_welcome(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(14)
        t = QLabel("Welcome to AeroOS 2")
        t.setStyleSheet("color: #ffffff; font-size: 32px; font-weight: 800; background: transparent;")
        s = QLabel("Let's set up your region, account, and Liquid Glass workspace.")
        s.setStyleSheet("color: #cbd5e1; font-size: 15px; background: transparent;")
        cmb = QComboBox()
        cmb.addItems(["English (United States)", "English (United Kingdom)", "Español", "Français", "Deutsch"])
        cmb.setFixedWidth(280)
        lay.addWidget(t)
        lay.addWidget(s)
        lay.addWidget(cmb)
        lay.addStretch()
        nxt = self._btn("Get Started  →")
        nxt.clicked.connect(lambda: self.stack.setCurrentIndex(1))
        lay.addWidget(nxt, alignment=Qt.AlignmentFlag.AlignRight)
        return w

    def _page_account(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(12)
        t = QLabel("Create Your Account")
        t.setStyleSheet("color: #ffffff; font-size: 24px; font-weight: 800; background: transparent;")
        lay.addWidget(t)

        self.in_name = QLineEdit()
        self.in_name.setPlaceholderText("Full Name (e.g. Isaiah)")
        self.in_user = QLineEdit()
        self.in_user.setPlaceholderText("Username (e.g. isaiah)")
        self.in_pass = QLineEdit()
        self.in_pass.setEchoMode(QLineEdit.EchoMode.Password)
        self.in_pass.setPlaceholderText("Password")
        for e in (self.in_name, self.in_user, self.in_pass):
            e.setStyleSheet("background: rgba(255,255,255,0.12); border: 1px solid rgba(255,255,255,0.25); border-radius: 12px; color: #fff; padding: 10px 14px; font-size: 14px;")
            lay.addWidget(e)

        lay.addStretch()
        row = QHBoxLayout()
        back = self._btn("←  Back", False)
        back.clicked.connect(lambda: self.stack.setCurrentIndex(0))
        nxt = self._btn("Next  →")
        nxt.clicked.connect(lambda: self.stack.setCurrentIndex(2))
        row.addWidget(back)
        row.addStretch()
        row.addWidget(nxt)
        lay.addLayout(row)
        return w

    def _page_glass(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(12)
        t = QLabel("Personalize Your Liquid Glass")
        t.setStyleSheet("color: #ffffff; font-size: 24px; font-weight: 800; background: transparent;")
        lay.addWidget(t)

        self.cmb_preset = QComboBox()
        self.cmb_preset.addItems(list(PRESETS.keys()))
        self.cmb_preset.setFixedWidth(280)
        lay.addWidget(self.cmb_preset)

        self.chk_center = QCheckBox("Center Taskbar Icons (Windows 11 Style)")
        self.chk_center.setChecked(True)
        self.chk_center.setStyleSheet("color: #f8fafc; font-size: 14px;")
        lay.addWidget(self.chk_center)

        lay.addStretch()
        row = QHBoxLayout()
        back = self._btn("←  Back", False)
        back.clicked.connect(lambda: self.stack.setCurrentIndex(1))
        fin = self._btn("Finish Setup  ✓")
        fin.clicked.connect(self._finish_oobe)
        row.addWidget(back)
        row.addStretch()
        row.addWidget(fin)
        lay.addLayout(row)
        return w

    def _page_ready(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.addStretch()
        t = QLabel("Getting things ready for you...")
        t.setAlignment(Qt.AlignmentFlag.AlignCenter)
        t.setStyleSheet("color: #ffffff; font-size: 28px; font-weight: 800; background: transparent;")
        lay.addWidget(t)
        lay.addStretch()
        return w

    def _finish_oobe(self):
        self.stack.setCurrentIndex(3)
        if not self.demo:
            user = (self.in_user.text() or "aero").strip().lower()
            pw = self.in_pass.text() or "aeroos"
            subprocess.call(["pkexec", "useradd", "-m", "-s", "/bin/bash", "-G", "sudo,audio,video,netdev", user])
            p = subprocess.Popen(["pkexec", "chpasswd"], stdin=subprocess.PIPE, text=True)
            p.communicate(f"{user}:{pw}\n")
            preset = PRESETS.get(self.cmb_preset.currentText(), {})
            preset["taskbarCentered"] = self.chk_center.isChecked()
            cfg_dir = Path(f"/home/{user}/.config/aeroos")
            cfg_dir.mkdir(parents=True, exist_ok=True)
            (cfg_dir / "glass.json").write_text(json.dumps(preset, indent=2), encoding="utf-8")
            Path("/var/lib/aeroos/oobe-pending").unlink(missing_ok=True)
        self.close()

    def showEvent(self, event):
        enable_x11_blur(int(self.winId()))
        super().showEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        screen = QApplication.primaryScreen().geometry()
        paint_liquid_glass_rect(p, QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), self.cfg, screen_geo=screen, global_pos=self.pos(), radius=24, opacity_override=0.80)


def main():
    app = QApplication(sys.argv)
    w = OOBEWindow(demo="--demo" in sys.argv)
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
