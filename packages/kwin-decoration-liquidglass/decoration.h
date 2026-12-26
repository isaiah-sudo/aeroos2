#pragma once

#include <KDecoration3/Decoration>
#include <KDecoration3/DecoratedWindow>
#include <KDecoration3/DecorationButtonGroup>
#include <QColor>
#include <QVariant>

namespace AeroOS {

struct GlassConfig {
    int cornerRadius = 16;
    double titlebarOpacity = 0.58;
    double rimIntensity = 0.65;
    QColor tintColor = QColor(240, 246, 255);
    QColor darkTintColor = QColor(24, 30, 44);
    bool darkMode = true;
    QString buttonStyle = QStringLiteral("ios-pills");
};

class LiquidGlassDecoration : public KDecoration3::Decoration {
    Q_OBJECT

public:
    explicit LiquidGlassDecoration(QObject *parent = nullptr, const QVariantList &args = QVariantList());
    ~LiquidGlassDecoration() override = default;

    void paint(QPainter *painter, const QRectF &repaintRegion) override;
    bool init() override;

    const GlassConfig &glassConfig() const { return m_config; }

private Q_SLOTS:
    void reconfigure();
    void updateButtonsGeometry();

private:
    void loadGlassConfig();
    void updateBorders();
    void updateBlurRegion();

    GlassConfig m_config;
    KDecoration3::DecorationButtonGroup *m_rightButtons = nullptr;
};

} // namespace AeroOS
