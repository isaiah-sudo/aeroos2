#include "decoration.h"
#include "button.h"

#include <KDecoration3/DecoratedWindow>
#include <KDecoration3/DecorationButtonGroup>
#include <KDecoration3/DecorationSettings>
#include <KPluginFactory>

#include <QDir>
#include <QFile>
#include <QJsonDocument>
#include <QJsonObject>
#include <QLinearGradient>
#include <QPainter>
#include <QPainterPath>
#include <QRegion>

K_PLUGIN_FACTORY_WITH_JSON(
    LiquidGlassDecorationFactory,
    "liquidglass.json",
    registerPlugin<AeroOS::LiquidGlassDecoration>();
)

namespace AeroOS {

LiquidGlassDecoration::LiquidGlassDecoration(QObject *parent, const QVariantList &args)
    : KDecoration3::Decoration(parent, args)
{
}

bool LiquidGlassDecoration::init()
{
    loadGlassConfig();

    const auto *w = window();
    connect(w, &KDecoration3::DecoratedWindow::activeChanged, this, [this]() { update(); });
    connect(w, &KDecoration3::DecoratedWindow::captionChanged, this, [this]() { update(); });
    connect(w, &KDecoration3::DecoratedWindow::iconChanged, this, [this]() { update(); });
    connect(w, &KDecoration3::DecoratedWindow::maximizedChanged, this, [this]() {
        updateBorders();
        updateBlurRegion();
        updateButtonsGeometry();
        update();
    });
    connect(w, &KDecoration3::DecoratedWindow::widthChanged, this, [this]() {
        updateBorders();
        updateBlurRegion();
        updateButtonsGeometry();
    });
    connect(w, &KDecoration3::DecoratedWindow::heightChanged, this, [this]() {
        updateBlurRegion();
    });

    connect(settings().get(), &KDecoration3::DecorationSettings::reconfigured,
            this, &LiquidGlassDecoration::reconfigure);

    m_rightButtons = new KDecoration3::DecorationButtonGroup(
        KDecoration3::DecorationButtonGroup::Position::Right,
        this,
        [this](KDecoration3::DecorationButtonType type, KDecoration3::Decoration *deco, QObject *parent) {
            return new LiquidGlassButton(type, qobject_cast<LiquidGlassDecoration *>(deco), parent);
        }
    );

    updateBorders();
    updateButtonsGeometry();
    updateBlurRegion();
    return true;
}

void LiquidGlassDecoration::reconfigure()
{
    loadGlassConfig();
    updateBorders();
    updateButtonsGeometry();
    updateBlurRegion();
    update();
}

void LiquidGlassDecoration::loadGlassConfig()
{
    m_config = GlassConfig{};
    const QString path = QDir::homePath() + QStringLiteral("/.config/aeroos/glass.json");
    QFile file(path);
    if (!file.open(QIODevice::ReadOnly)) {
        return;
    }
    const QJsonDocument doc = QJsonDocument::fromJson(file.readAll());
    if (!doc.isObject()) {
        return;
    }
    const QJsonObject obj = doc.object();
    if (obj.contains(QStringLiteral("cornerRadius"))) {
        m_config.cornerRadius = qBound(4, obj.value(QStringLiteral("cornerRadius")).toInt(16), 28);
    }
    if (obj.contains(QStringLiteral("glassOpacity"))) {
        m_config.titlebarOpacity = qBound(0.20, obj.value(QStringLiteral("glassOpacity")).toDouble(0.58), 0.95);
    }
    if (obj.contains(QStringLiteral("rimIntensity"))) {
        m_config.rimIntensity = qBound(0.0, obj.value(QStringLiteral("rimIntensity")).toDouble(0.65), 1.0);
    }
    if (obj.contains(QStringLiteral("darkMode"))) {
        m_config.darkMode = obj.value(QStringLiteral("darkMode")).toBool(true);
    }
    if (obj.contains(QStringLiteral("buttonStyle"))) {
        m_config.buttonStyle = obj.value(QStringLiteral("buttonStyle")).toString(QStringLiteral("ios-pills"));
    }
    if (obj.contains(QStringLiteral("tintColor"))) {
        const QColor c(obj.value(QStringLiteral("tintColor")).toString());
        if (c.isValid()) {
            m_config.tintColor = c;
            m_config.darkTintColor = c;
        }
    }
}

void LiquidGlassDecoration::updateBorders()
{
    const bool maximized = window()->isMaximized();
    const int top = 38;
    const int side = maximized ? 0 : 1;
    const int bottom = maximized ? 0 : 1;
    setBorders(QMargins(side, top, side, bottom));
    setTitleBar(QRectF(side, 0, qMax(0.0, size().width() - 2 * side), static_cast<qreal>(top)));
}

void LiquidGlassDecoration::updateButtonsGeometry()
{
    if (!m_rightButtons) {
        return;
    }
    m_rightButtons->setSpacing(6);
    const int rightPad = window()->isMaximized() ? 10 : 12;
    const qreal totalWidth = m_rightButtons->geometry().width();
    const qreal x = size().width() - rightPad - totalWidth;
    const qreal y = (38.0 - 24.0) / 2.0;
    m_rightButtons->setPos(QPointF(qMax(0.0, x), y));
}

void LiquidGlassDecoration::updateBlurRegion()
{
    const QRect r(0, 0, qRound(size().width()), qRound(size().height()));
    if (window()->isMaximized()) {
        setBlurRegion(QRegion(r));
        return;
    }
    QPainterPath path;
    path.addRoundedRect(QRectF(r), m_config.cornerRadius, m_config.cornerRadius);
    setBlurRegion(QRegion(path.toFillPolygon().toPolygon()));
}

void LiquidGlassDecoration::paint(QPainter *painter, const QRectF &repaintRegion)
{
    Q_UNUSED(repaintRegion);
    painter->save();
    painter->setRenderHint(QPainter::Antialiasing, true);

    const QRectF fullRect(0, 0, size().width(), size().height());
    const bool active = window()->isActive();
    const bool maximized = window()->isMaximized();
    const qreal radius = maximized ? 0.0 : static_cast<qreal>(m_config.cornerRadius);

    QPainterPath framePath;
    if (radius > 0.0) {
        framePath.addRoundedRect(fullRect, radius, radius);
    } else {
        framePath.addRect(fullRect);
    }

    // Base translucent glass fill
    QColor base = m_config.darkMode ? m_config.darkTintColor : m_config.tintColor;
    const qreal alpha = active ? m_config.titlebarOpacity : qMax(0.25, m_config.titlebarOpacity - 0.14);
    base.setAlphaF(alpha);

    QLinearGradient glassGrad(0, 0, 0, 42);
    QColor topCol = base;
    topCol.setAlphaF(qMin(0.95, alpha + 0.10));
    QColor botCol = base;
    glassGrad.setColorAt(0.0, topCol);
    glassGrad.setColorAt(1.0, botCol);

    painter->fillPath(framePath, glassGrad);

    // Specular iOS 26 top rim highlight
    if (m_config.rimIntensity > 0.01) {
        QLinearGradient rimGrad(0, 0, fullRect.width(), 0);
        QColor c1(255, 255, 255, qRound(140 * m_config.rimIntensity));
        QColor c2(150, 225, 255, qRound(185 * m_config.rimIntensity));
        QColor c3(255, 255, 255, qRound(110 * m_config.rimIntensity));
        rimGrad.setColorAt(0.0, c1);
        rimGrad.setColorAt(0.5, c2);
        rimGrad.setColorAt(1.0, c3);

        QPen rimPen(QBrush(rimGrad), 1.25);
        painter->setPen(rimPen);
        painter->drawPath(framePath.translated(0.5, 0.5));
    }

    // App icon on left of titlebar
    const QIcon appIcon = window()->icon();
    if (!appIcon.isNull()) {
        appIcon.paint(painter, QRect(12, 9, 20, 20));
    }

    // Title text
    const QString caption = window()->caption();
    QFont font = settings()->font();
    font.setPointSizeF(10.0);
    font.setWeight(active ? QFont::DemiBold : QFont::Medium);
    painter->setFont(font);

    QColor textColor = m_config.darkMode ? QColor(245, 248, 255, active ? 245 : 165)
                                         : QColor(18, 24, 38, active ? 235 : 145);
    painter->setPen(textColor);

    const qreal leftStart = appIcon.isNull() ? 16.0 : 40.0;
    const qreal rightOccupied = m_rightButtons ? m_rightButtons->geometry().width() + 24.0 : 110.0;
    const QRectF titleRect(leftStart, 0.0, qMax(40.0, fullRect.width() - rightOccupied - leftStart), 38.0);
    const QString elided = painter->fontMetrics().elidedText(caption, Qt::ElideRight, qRound(titleRect.width()));
    painter->drawText(titleRect, Qt::AlignVCenter | Qt::AlignLeft, elided);

    if (m_rightButtons) {
        m_rightButtons->paint(painter, repaintRegion);
    }

    painter->restore();
}

} // namespace AeroOS

#include "decoration.moc"
