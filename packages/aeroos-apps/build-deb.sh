#!/usr/bin/env bash
set -euo pipefail

SRC_DIR="$(cd "$(dirname "$0")" && pwd)"
OUT_DIR="${1:-/workspace/dist/debs}"
PKG_DIR="/tmp/pkg-aeroos-apps"

rm -rf "$PKG_DIR"
mkdir -p "$PKG_DIR/DEBIAN" "$PKG_DIR/opt/aeroos/apps" "$PKG_DIR/usr/bin" "$PKG_DIR/usr/share/applications" "$OUT_DIR"

cp "$SRC_DIR/"*.py "$PKG_DIR/opt/aeroos/apps/"

for app in store monitor browser; do
    cat > "$PKG_DIR/usr/bin/aeroos-$app" <<EOF
#!/usr/bin/env bash
export QT_STYLE_OVERRIDE=kvantum
exec python3 /opt/aeroos/apps/aero_${app}.py "\$@"
EOF
    chmod +x "$PKG_DIR/usr/bin/aeroos-$app"
done

cat > "$PKG_DIR/DEBIAN/control" <<'EOF'
Package: aeroos-apps
Version: 2.0.0
Section: utils
Priority: optional
Architecture: all
Depends: python3, python3-pyqt6, python3-pyqt6.qtwebengine, python3-psutil
Maintainer: AeroOS Project <dev@aeroos.org>
Description: AeroOS 2 Core Liquid Glass Apps (Store, Monitor, Browser)
 Provides Aero Store (APT GUI), Aero System Monitor, and Aero Browser.
EOF

dpkg-deb --build --root-owner-group "$PKG_DIR" "$OUT_DIR/aeroos-apps_2.0.0_all.deb"
rm -rf "$PKG_DIR"
echo "Built $OUT_DIR/aeroos-apps_2.0.0_all.deb"
