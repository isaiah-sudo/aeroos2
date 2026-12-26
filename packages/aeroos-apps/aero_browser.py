#!/usr/bin/env python3
"""Aero Browser — Lightweight Liquid Glass QtWebEngine Browser."""
import sys
from PyQt6.QtCore import QUrl
from PyQt6.QtWidgets import QApplication, QHBoxLayout, QLineEdit, QMainWindow, QPushButton, QVBoxLayout, QWidget
from PyQt6.QtWebEngineWidgets import QWebEngineView


class AeroBrowser(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Aero Browser")
        self.resize(1100, 720)
        central = QWidget()
        self.setCentralWidget(central)
        lay = QVBoxLayout(central)
        lay.setContentsMargins(8, 8, 8, 8)

        bar = QHBoxLayout()
        self.url = QLineEdit("https://www.debian.org")
        self.url.setStyleSheet("background: #1e293b; color: #f8fafc; border-radius: 10px; padding: 6px 12px;")
        go = QPushButton("Go")
        go.clicked.connect(lambda: self.view.setUrl(QUrl(self.url.text())))
        bar.addWidget(self.url, 1)
        bar.addWidget(go)
        lay.addLayout(bar)

        self.view = QWebEngineView()
        self.view.setUrl(QUrl("https://www.debian.org"))
        lay.addWidget(self.view, 1)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = AeroBrowser()
    w.show()
    sys.exit(app.exec())
