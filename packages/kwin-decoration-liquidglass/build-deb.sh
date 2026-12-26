#!/usr/bin/env bash
set -euo pipefail

SRC_DIR="$(cd "$(dirname "$0")" && pwd)"
OUT_DIR="${1:-/workspace/dist/debs}"
BUILD_DIR="/tmp/build-kwin-liquidglass"
PKG_DIR="/tmp/pkg-kwin-liquidglass"

rm -rf "$BUILD_DIR" "$PKG_DIR"
mkdir -p "$BUILD_DIR" "$PKG_DIR/DEBIAN" "$OUT_DIR"

cmake -S "$SRC_DIR" -B "$BUILD_DIR" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_INSTALL_PREFIX=/usr

cmake --build "$BUILD_DIR" -j"$(nproc)"
DESTDIR="$PKG_DIR" cmake --install "$BUILD_DIR"

cat > "$PKG_DIR/DEBIAN/control" <<'EOF'
Package: kwin-decoration-liquidglass
Version: 2.0.0
Section: kde
Priority: optional
Architecture: amd64
Depends: kwin-x11, libkdecorations3-6, libqt6core6t64, libqt6gui6, libqt6widgets6
Maintainer: AeroOS Project <dev@aeroos.org>
Description: iOS 26-inspired Liquid Glass window decoration for KWin 6
 Native C++20 KDecoration3 plugin providing translucent frosted glass
 titlebars, specular rim highlights, rounded corners, and live theming.
EOF

dpkg-deb --build --root-owner-group "$PKG_DIR" "$OUT_DIR/kwin-decoration-liquidglass_2.0.0_amd64.deb"
rm -rf "$BUILD_DIR" "$PKG_DIR"
echo "Built $OUT_DIR/kwin-decoration-liquidglass_2.0.0_amd64.deb"
