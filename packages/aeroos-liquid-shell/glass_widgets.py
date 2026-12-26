"""Shared frameless Liquid Glass window chrome for all first-party AeroOS 2 apps."""
from PyQt6.QtCore import QPoint, QRectF, Qt
from PyQt6.QtGui import QColor, QIcon, QPainter, QPainterPath
from PyQt6.QtWidgets import QApplication, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from glass_config import load_config
from glass_renderer import enable_x11_blur, paint_liquid_glass_rect


class GlassWindow(QWidget):
    """Frameless, draggable Liquid Glass window with soft 3D shadow and iOS pill controls."""

    def __init__(self, title: str, width: int = 860, height: int = 580, opacity: float = 0.72):
        super().__init__()
        QIcon.setThemeName("Papirus-Dark")
        self.cfg = load_config()
        self._glass_opacity = opacity
        self._drag_pos: QPoint | None = None
        self.setWindowTitle(title)
        self.resize(width + 24, height + 24)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        # Outer shadow gutter (12px)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(12, 12, 12, 12)
        outer.setSpacing(0)

        # Custom 44px Liquid Glass Titlebar
        self.titlebar = QWidget()
        self.titlebar.setFixedHeight(44)
        tb = QHBoxLayout(self.titlebar)
        tb.setContentsMargins(18, 8, 14, 4)
        tb.setSpacing(8)

        self.title_lbl = QLabel(f"✦  {title}")
        self.title_lbl.setStyleSheet("color: #f8fafc; font-size: 13px; font-weight: 700; background: transparent;")
        tb.addWidget(self.title_lbl)
        tb.addStretch()

        btn_specs = [
            ("–", "rgba(255,255,255,0.16)", "rgba(255,210,95,0.85)", self.showMinimized),
            ("□", "rgba(255,255,255,0.16)", "rgba(90,220,145,0.85)", self._toggle_max),
            ("✕", "rgba(255,95,115,0.65)", "rgba(255,84,106,0.95)", self.close),
        ]
        for glyph, bg, hov, slot in btn_specs:
            b = QPushButton(glyph)
            b.setFixedSize(24, 24)
            b.setStyleSheet(
                f"""
                QPushButton {{
                    background: {bg};
                    border: 1px solid rgba(255,255,255,0.30);
                    border-radius: 12px;
                    color: #ffffff;
                    font-size: 11px;
                    font-weight: 700;
                }}
                QPushButton:hover {{ background: {hov}; border-color: #ffffff; }}
                """
            )
            b.clicked.connect(slot)
            tb.addWidget(b)

        outer.addWidget(self.titlebar)

        self.body = QWidget()
        self.body_layout = QVBoxLayout(self.body)
        self.body_layout.setContentsMargins(24, 12, 24, 24)
        self.body_layout.setSpacing(14)
        outer.addWidget(self.body, 1)

        self._center_on_screen()

    def _center_on_screen(self):
        screen = QApplication.primaryScreen().geometry()
        self.move(screen.center().x() - self.width() // 2, screen.center().y() - self.height() // 2 - 18)

    def _toggle_max(self):
        self.showNormal() if self.isMaximized() else self.showMaximized()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and event.position().y() <= 56:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if self._drag_pos is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        self._drag_pos = None

    def showEvent(self, event):
        enable_x11_blur(int(self.winId()))
        super().showEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        # Soft 3D drop shadow
        inner = QRectF(self.rect()).adjusted(12, 12, -12, -12)
        for i, alpha in [(8, 18), (5, 28), (2, 42)]:
            sp = QPainterPath()
            sp.addRoundedRect(inner.adjusted(-i, -i + 3, i, i + 3), 22 + i, 22 + i)
            p.fillPath(sp, QColor(0, 0, 0, alpha))

        screen = QApplication.primaryScreen().geometry()
        paint_liquid_glass_rect(
            p,
            inner,
            self.cfg,
            screen_geo=screen,
            global_pos=self.pos() + QPoint(12, 12),
            radius=20,
            opacity_override=self._glass_opacity,
        )
