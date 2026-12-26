#!/usr/bin/env python3
"""Aero Store — Liquid Glass APT Software Center."""
import subprocess
import sys
from PyQt6.QtCore import Qt, QRectF
from PyQt6.QtGui import QPainter
from PyQt6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

sys.path.insert(0, "/opt/aeroos/shell")
try:
    from glass_config import load_config
    from glass_widgets import GlassWindow
except Exception:
    GlassWindow = QWidget

FEATURED = [
    ("firefox-esr", "Firefox ESR — Fast, private web browser"),
    ("chromium", "Chromium — Open-source web browser"),
    ("vlc", "VLC Media Player — Play any video or audio"),
    ("gimp", "GIMP — Image & photo editor"),
    ("htop", "htop — Interactive terminal process viewer"),
    ("git", "Git — Distributed version control"),
]


class AeroStoreWindow(GlassWindow):
    def __init__(self):
        super().__init__("Aero Store (APT)", width=820, height=540, opacity=0.76)

        hdr = QLabel("✦  Aero Store — Debian APT Software Center")
        hdr.setStyleSheet("color: #ffffff; font-size: 20px; font-weight: 800; background: transparent;")
        self.body_layout.addWidget(hdr)

        srow = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search Debian APT packages (e.g. blender, neovim, python3)...")
        self.search.setStyleSheet("background: rgba(255,255,255,0.12); border: 1px solid rgba(255,255,255,0.25); border-radius: 12px; color: #fff; padding: 8px 14px;")
        btn_s = QPushButton("Search APT")
        btn_s.setStyleSheet("QPushButton { background: #3b82f6; border-radius: 12px; color: #fff; padding: 8px 16px; font-weight: 700; }")
        btn_s.clicked.connect(self._do_search)
        srow.addWidget(self.search, 1)
        srow.addWidget(btn_s)
        self.body_layout.addLayout(srow)

        self.list_w = QListWidget()
        self.list_w.setStyleSheet("QListWidget { background: rgba(0,0,0,0.25); border: 1px solid rgba(255,255,255,0.15); border-radius: 14px; color: #f8fafc; padding: 8px; font-size: 13px; }")
        for pkg, desc in FEATURED:
            self.list_w.addItem(f"{pkg}  —  {desc}")
        self.body_layout.addWidget(self.list_w, 1)

        brow = QHBoxLayout()
        btn_inst = QPushButton("Install Selected via APT")
        btn_inst.setStyleSheet("QPushButton { background: #10b981; border-radius: 12px; color: #fff; padding: 10px 20px; font-weight: 700; }")
        btn_inst.clicked.connect(self._install_selected)
        brow.addStretch()
        brow.addWidget(btn_inst)
        self.body_layout.addLayout(brow)

    def _do_search(self):
        q = self.search.text().strip()
        if not q:
            return
        self.list_w.clear()
        try:
            out = subprocess.check_output(["apt-cache", "search", q], text=True)
            for line in out.splitlines()[:40]:
                self.list_w.addItem(line)
        except Exception as e:
            self.list_w.addItem(f"Search error: {e}")

    def _install_selected(self):
        item = self.list_w.currentItem()
        if not item:
            return
        pkg = item.text().split()[0]
        subprocess.Popen(["qterminal", "-e", f"sudo apt update && sudo apt install -y {pkg}"])

if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = AeroStoreWindow()
    w.show()
    sys.exit(app.exec())
