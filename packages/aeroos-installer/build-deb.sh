#!/usr/bin/env bash
set -euo pipefail

SRC_DIR="$(cd "$(dirname "$0")" && pwd)"
OUT_DIR="${1:-/workspace/dist/debs}"
PKG_DIR="/tmp/pkg-aeroos-installer"

rm -rf "$PKG_DIR"
mkdir -p "$PKG_DIR/DEBIAN" "$PKG_DIR/opt/aeroos/installer" "$PKG_DIR/usr/bin" "$PKG_DIR/usr/share/applications" "$OUT_DIR"

cp "$SRC_DIR/installer_ui.py" "$PKG_DIR/opt/aeroos/installer/"

cat > "$PKG_DIR/usr/bin/aeroos-installer" <<'EOF'
#!/usr/bin/env bash
export QT_STYLE_OVERRIDE=kvantum
if [ "$(id -u)" -ne 0 ] && command -v pkexec >/dev/null 2>&1; then
    exec pkexec env DISPLAY="$DISPLAY" XAUTHORITY="$XAUTHORITY" QT_STYLE_OVERRIDE=kvantum python3 /opt/aeroos/installer/installer_ui.py "$@"
fi
exec python3 /opt/aeroos/installer/installer_ui.py "$@"
EOF
chmod +x "$PKG_DIR/usr/bin/aeroos-installer"

cat > "$PKG_DIR/usr/share/applications/aeroos-installer.desktop" <<'EOF'
[Desktop Entry]
Name=Install AeroOS 2
Comment=Install AeroOS 2 to disk (Standard or OEM First-Boot Mode)
Exec=/usr/bin/aeroos-installer
Icon=drive-harddisk
Terminal=false
Type=Application
Categories=System;
EOF

cat > "$PKG_DIR/DEBIAN/control" <<'EOF'
Package: aeroos-installer
Version: 2.0.0
Section: admin
Priority: optional
Architecture: all
Depends: python3, python3-pyqt6, parted, dosfstools, e2fsprogs, squashfs-tools, grub-pc-bin, grub-efi-amd64-bin
Maintainer: AeroOS Project <dev@aeroos.org>
Description: AeroOS 2 Windows-style Dual-Mode OS Installer
 Supports Standard/OEM Pre-Install (arms First-Boot OOBE) and Express Install.
EOF

dpkg-deb --build --root-owner-group "$PKG_DIR" "$OUT_DIR/aeroos-installer_2.0.0_all.deb"
rm -rf "$PKG_DIR"
echo "Built $OUT_DIR/aeroos-installer_2.0.0_all.deb"
