"""Guaranteed crisp icon loader with Papirus SVG resolution & custom Liquid Glass emblems."""
import os
from pathlib import Path
from PyQt6.QtCore import Qt, QRectF
from PyQt6.QtGui import QBrush, QColor, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QRadialGradient


def init_icon_theme():
    QIcon.setThemeSearchPaths(["/usr/share/icons", "/usr/share/pixmaps"])
    QIcon.setThemeName("Papirus")


def _paint_glass_orb(size: int = 48) -> QIcon:
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    # Outer cyan/blue aura
    aura = QRadialGradient(size / 2, size / 2, size / 2)
    aura.setColorAt(0.0, QColor(56, 189, 248, 240))
    aura.setColorAt(0.72, QColor(37, 99, 235, 225))
    aura.setColorAt(0.92, QColor(147, 197, 253, 180))
    aura.setColorAt(1.0, QColor(255, 255, 255, 0))
    p.setBrush(QBrush(aura))
    p.setPen(QPen(QColor(224, 242, 254, 210), 1.5))
    p.drawEllipse(QRectF(2, 2, size - 4, size - 4))

    # 4-pane Windows 7 flag inside orb
    mid = size / 2.0
    gap = size * 0.04
    q = size * 0.27
    panes = [
        (QRectF(q, q, mid - gap - q, mid - gap - q), QColor(255, 110, 80, 235)),
        (QRectF(mid + gap, q, size - q - (mid + gap), mid - gap - q), QColor(110, 225, 120, 235)),
        (QRectF(q, mid + gap, mid - gap - q, size - q - (mid + gap)), QColor(80, 185, 255, 235)),
        (QRectF(mid + gap, mid + gap, size - q - (mid + gap), size - q - (mid + gap)), QColor(255, 215, 75, 235)),
    ]
    p.setPen(Qt.PenStyle.NoPen)
    for rect, col in panes:
        p.setBrush(col)
        p.drawRoundedRect(rect, 2.5, 2.5)

    # Top specular glass reflection
    shine = QLinearGradient(0, 2, 0, size * 0.52)
    shine.setColorAt(0.0, QColor(255, 255, 255, 155))
    shine.setColorAt(1.0, QColor(255, 255, 255, 0))
    p.setBrush(QBrush(shine))
    p.drawEllipse(QRectF(size * 0.16, 4, size * 0.68, size * 0.36))
    p.end()
    return QIcon(pm)


def get_icon(name: str, fallback_color: str = "#3b82f6") -> QIcon:
    if name == "aero-start-orb":
        return _paint_glass_orb(48)

    if name and os.path.exists(name):
        return QIcon(name)

    ic = QIcon.fromTheme(name)
    if not ic.isNull():
        return ic

    # Direct file fallback in Papirus / pixmaps
    for base in [
        f"/usr/share/icons/Papirus/48x48/apps/{name}.svg",
        f"/usr/share/icons/Papirus/48x48/places/{name}.svg",
        f"/usr/share/icons/Papirus/48x48/devices/{name}.svg",
        f"/usr/share/icons/Papirus/48x48/categories/{name}.svg",
        f"/usr/share/icons/hicolor/256x256/apps/{name}.png",
        f"/usr/share/pixmaps/{name}.png",
        f"/usr/share/pixmaps/{name}.svg",
    ]:
        if os.path.exists(base):
            return QIcon(base)

    # Crisp colored glass tile fallback
    pm = QPixmap(48, 48)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setBrush(QColor(fallback_color))
    p.setPen(QPen(QColor(255, 255, 255, 180), 1.5))
    p.drawRoundedRect(QRectF(4, 4, 40, 40), 10, 10)
    p.end()
    return QIcon(pm)
