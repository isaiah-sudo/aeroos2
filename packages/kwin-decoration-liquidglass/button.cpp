#include "button.h"
#include "decoration.h"

#include <KDecoration3/DecoratedWindow>
#include <QPainter>
#include <QPainterPath>

namespace AeroOS {

LiquidGlassButton::LiquidGlassButton(KDecoration3::DecorationButtonType type,
                                     LiquidGlassDecoration *decoration,
                                     QObject *parent)
    : KDecoration3::DecorationButton(type, decoration, parent)
{
    setGeometry(QRectF(0, 0, 28, 26));
    connect(this, &KDecoration3::DecorationButton::hoveredChanged, this, [this]() { update(); });
    connect(this, &KDecoration3::DecorationButton::pressedChanged, this, [this]() { update(); });
}

void LiquidGlassButton::paint(QPainter *painter, const QRectF &repaintRegion)
{
    Q_UNUSED(repaintRegion);
    if (!isVisible()) {
        return;
    }

    auto *deco = qobject_cast<LiquidGlassDecoration *>(decoration());
    const bool dark = deco ? deco->glassConfig().darkMode : true;
    const QString style = deco ? deco->glassConfig().buttonStyle : QStringLiteral("ios-pills");

    painter->save();
    painter->setRenderHint(QPainter::Antialiasing, true);

    const QRectF r = geometry().adjusted(2, 2, -2, -2);
    const bool hovered = isHovered();
    const bool pressed = isPressed();

    QColor bg;
    if (type() == KDecoration3::DecorationButtonType::Close) {
        bg = pressed ? QColor(235, 68, 90, 235)
           : hovered ? QColor(255, 84, 106, 210)
                     : QColor(255, 95, 115, style == QLatin1String("ios-pills") ? 145 : 40);
    } else if (type() == KDecoration3::DecorationButtonType::Maximize) {
        bg = pressed ? QColor(72, 205, 130, 220)
           : hovered ? QColor(90, 220, 145, 195)
                     : QColor(255, 255, 255, dark ? 42 : 65);
    } else {
        bg = pressed ? QColor(250, 195, 70, 220)
           : hovered ? QColor(255, 210, 95, 195)
                     : QColor(255, 255, 255, dark ? 42 : 65);
    }

    if (style == QLatin1String("ios-pills")) {
        painter->setPen(QPen(QColor(255, 255, 255, hovered ? 160 : 85), 1.0));
        painter->setBrush(bg);
        painter->drawEllipse(r);
    } else {
        QPainterPath p;
        p.addRoundedRect(r, 6, 6);
        painter->fillPath(p, bg);
    }

    // Crisp glyph
    const QColor glyphColor = (hovered || type() == KDecoration3::DecorationButtonType::Close)
        ? QColor(255, 255, 255, 240)
        : (dark ? QColor(240, 245, 255, 210) : QColor(25, 32, 48, 210));
    painter->setPen(QPen(glyphColor, 1.4, Qt::SolidLine, Qt::RoundCap, Qt::RoundJoin));
    painter->setBrush(Qt::NoBrush);

    const QPointF c = r.center();
    if (type() == KDecoration3::DecorationButtonType::Close) {
        painter->drawLine(c + QPointF(-3.2, -3.2), c + QPointF(3.2, 3.2));
        painter->drawLine(c + QPointF(3.2, -3.2), c + QPointF(-3.2, 3.2));
    } else if (type() == KDecoration3::DecorationButtonType::Maximize) {
        painter->drawRoundedRect(QRectF(c.x() - 3.3, c.y() - 3.3, 6.6, 6.6), 1.2, 1.2);
    } else if (type() == KDecoration3::DecorationButtonType::Minimize) {
        painter->drawLine(c + QPointF(-3.5, 1.5), c + QPointF(3.5, 1.5));
    }

    painter->restore();
}

} // namespace AeroOS

#include "button.moc"
