"""Shared Liquid Glass window base for all first-party AeroOS 2/3 apps (unified KWin chrome)."""
from PyQt6.QtCore import QPoint, QRectF, Qt
from PyQt6.QtGui import QIcon, QPainter
from PyQt6.QtWidgets import QApplication, QVBoxLayout, QWidget

from glass_config import load_config
from glass_renderer import enable_x11_blur, paint_liquid_glass_rect


class GlassWindow(QWidget):
    """Standard KWin-decorated Liquid Glass window so every app shares unified titlebar & X buttons."""

    def __init__(self, title: str, width: int = 860, height: int = 580, opacity: float = 0.78):
        super().__init__()
        QIcon.setThemeName("Papirus-Dark")
        self.cfg = load_config()
        self._glass_opacity = opacity
        self.setWindowTitle(title)
        self.resize(width, height)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        self.body_layout = QVBoxLayout(self)
        self.body_layout.setContentsMargins(20, 16, 20, 20)
        self.body_layout.setSpacing(12)
        self._center_on_screen()

    def _center_on_screen(self):
        screen = QApplication.primaryScreen().geometry()
        self.move(screen.center().x() - self.width() // 2, screen.center().y() - self.height() // 2 - 20)

    def showEvent(self, event):
        enable_x11_blur(int(self.winId()))
        super().showEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        screen = QApplication.primaryScreen().geometry()
        paint_liquid_glass_rect(
            p,
            QRectF(self.rect()),
            self.cfg,
            screen_geo=screen,
            global_pos=self.mapToGlobal(QPoint(0, 0)),
            radius=0,
            opacity_override=self._glass_opacity,
        )
