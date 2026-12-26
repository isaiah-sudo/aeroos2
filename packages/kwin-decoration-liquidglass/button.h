#pragma once

#include <KDecoration3/DecorationButton>

namespace AeroOS {

class LiquidGlassDecoration;

class LiquidGlassButton : public KDecoration3::DecorationButton {
    Q_OBJECT

public:
    explicit LiquidGlassButton(KDecoration3::DecorationButtonType type,
                               LiquidGlassDecoration *decoration,
                               QObject *parent = nullptr);
    ~LiquidGlassButton() override = default;

    void paint(QPainter *painter, const QRectF &repaintRegion) override;
};

} // namespace AeroOS
