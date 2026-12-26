#!/usr/bin/env bash
set -euo pipefail

SRC_DIR="$(cd "$(dirname "$0")" && pwd)"
OUT_DIR="${1:-/workspace/dist/debs}"
PKG_DIR="/tmp/pkg-aeroos-oobe"

rm -rf "$PKG_DIR"
mkdir -p "$PKG_DIR/DEBIAN" "$PKG_DIR/opt/aeroos/oobe" "$PKG_DIR/usr/bin" "$OUT_DIR"

cp "$SRC_DIR/oobe_ui.py" "$PKG_DIR/opt/aeroos/oobe/"

cat > "$PKG_DIR/usr/bin/aeroos-oobe" <<'EOF'
#!/usr/bin/env bash
export QT_STYLE_OVERRIDE=kvantum
exec python3 /opt/aeroos/oobe/oobe_ui.py "$@"
EOF
chmod +x "$PKG_DIR/usr/bin/aeroos-oobe"

cat > "$PKG_DIR/DEBIAN/control" <<'EOF'
Package: aeroos-oobe
Version: 2.0.0
Section: admin
Priority: optional
Architecture: all
Depends: python3, python3-pyqt6
Maintainer: AeroOS Project <dev@aeroos.org>
Description: AeroOS 2 First-Boot Out-Of-Box Experience (OOBE)
 Windows 11-style personal setup wizard launched automatically on first boot
 after OEM or standard installation.
EOF

dpkg-deb --build --root-owner-group "$PKG_DIR" "$OUT_DIR/aeroos-oobe_2.0.0_all.deb"
rm -rf "$PKG_DIR"
echo "Built $OUT_DIR/aeroos-oobe_2.0.0_all.deb"
