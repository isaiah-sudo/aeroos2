"""Dual-layer Liquid Glass renderer: KWin X11 blur + live-sampled Gaussian frosted backdrop."""
import os
from functools import lru_cache
from PIL import Image, ImageEnhance, ImageFilter
from PyQt6.QtCore import QRect, QRectF, Qt
from PyQt6.QtGui import QBrush, QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPen

try:
    from Xlib import display as xdisplay, Xatom
    HAS_XLIB = True
except Exception:
    HAS_XLIB = False


def enable_x11_blur(win_id: int) -> None:
    """Ask KWin to apply real-time dual-Kawase blur behind this window."""
    if not HAS_XLIB or not win_id:
        return
    try:
        d = xdisplay.Display()
        w = d.create_resource_object("window", int(win_id))
        atom = d.intern_atom("_KDE_NET_WM_BLUR_BEHIND_REGION")
        w.change_property(atom, Xatom.CARDINAL, 32, [0])
        d.flush()
        d.close()
    except Exception:
        pass


@lru_cache(maxsize=6)
def _blurred_wallpaper_qimage(path: str, width: int, height: int, blur_radius: int) -> QImage:
    if not path or not os.path.exists(path):
        img = Image.new("RGB", (max(1, width), max(1, height)), (18, 28, 48))
    else:
        img = Image.open(path).convert("RGB").resize((max(1, width), max(1, height)), Image.Resampling.BILINEAR)
    img = ImageEnhance.Color(img).enhance(1.35)
    if blur_radius > 0:
        img = img.filter(ImageFilter.GaussianBlur(radius=max(4, blur_radius // 2)))
    data = img.tobytes("raw", "RGB")
    qimg = QImage(data, img.width, img.height, img.width * 3, QImage.Format.Format_RGB888)
    return qimg.copy()


def paint_liquid_glass_rect(
    painter: QPainter,
    rect: QRectF,
    cfg: dict,
    screen_geo: QRect | None = None,
    global_pos=None,
    radius: float | None = None,
    opacity_override: float | None = None,
) -> None:
    """Paint an authentic iOS 26-inspired Liquid Glass surface with frosted backdrop, tint, and specular rim."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    r = float(cfg.get("cornerRadius", 18) if radius is None else radius)
    path = QPainterPath()
    if r > 0:
        path.addRoundedRect(rect, r, r)
    else:
        path.addRect(rect)

    painter.setClipPath(path)

    # 1. Sampled Gaussian-blurred wallpaper backdrop
    if screen_geo is not None and global_pos is not None:
        bg = _blurred_wallpaper_qimage(
            cfg.get("wallpaper", ""),
            screen_geo.width(),
            screen_geo.height(),
            int(cfg.get("blurRadius", 28)),
        )
        src = QRectF(
            max(0, global_pos.x() - screen_geo.x()),
            max(0, global_pos.y() - screen_geo.y()),
            rect.width(),
            rect.height(),
        )
        painter.drawImage(rect, bg, src)

    # 2. Translucent tinted glass layer
    tint = QColor(cfg.get("tintColor", "#16223c"))
    alpha = float(cfg.get("glassOpacity", 0.56) if opacity_override is None else opacity_override)
    tint.setAlphaF(max(0.15, min(0.92, alpha)))
    painter.fillRect(rect, tint)

    # 3. Multi-stop iOS 26 refractive sheen & bottom caustic bounce
    sheen = QLinearGradient(rect.topLeft(), rect.bottomLeft())
    sheen.setColorAt(0.0, QColor(255, 255, 255, 52))
    sheen.setColorAt(0.30, QColor(255, 255, 255, 14))
    sheen.setColorAt(0.75, QColor(0, 0, 0, 12))
    sheen.setColorAt(1.0, QColor(120, 200, 255, 26))
    painter.fillRect(rect, sheen)

    painter.setClipping(False)

    # 4. Specular iOS 26 rim light border
    rim = float(cfg.get("rimIntensity", 0.72))
    if rim > 0.01:
        rim_grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
        rim_grad.setColorAt(0.0, QColor(255, 255, 255, int(195 * rim)))
        rim_grad.setColorAt(0.45, QColor(165, 225, 255, int(130 * rim)))
        rim_grad.setColorAt(1.0, QColor(255, 255, 255, int(65 * rim)))
        painter.setPen(QPen(QBrush(rim_grad), 1.4))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path)

    painter.restore()
