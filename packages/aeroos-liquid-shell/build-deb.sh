#!/usr/bin/env bash
set -euo pipefail

SRC_DIR="$(cd "$(dirname "$0")" && pwd)"
OUT_DIR="${1:-/workspace/dist/debs}"
PKG_DIR="/tmp/pkg-aeroos-shell"

rm -rf "$PKG_DIR"
mkdir -p "$PKG_DIR/DEBIAN" \
         "$PKG_DIR/opt/aeroos/shell" \
         "$PKG_DIR/usr/bin" \
         "$PKG_DIR/usr/share/applications" \
         "$PKG_DIR/usr/share/xsessions" \
         "$OUT_DIR"

cp "$SRC_DIR/"*.py "$PKG_DIR/opt/aeroos/shell/"

cat > "$PKG_DIR/usr/bin/aeroos-shell" <<'EOF'
#!/usr/bin/env bash
export QT_STYLE_OVERRIDE=kvantum
export PYTHONPATH=/opt/aeroos/shell
exec python3 /opt/aeroos/shell/shell_main.py "$@"
EOF
chmod +x "$PKG_DIR/usr/bin/aeroos-shell"

cat > "$PKG_DIR/usr/bin/aeroos-settings" <<'EOF'
#!/usr/bin/env bash
export QT_STYLE_OVERRIDE=kvantum
export PYTHONPATH=/opt/aeroos/shell
exec python3 /opt/aeroos/shell/settings_studio.py "$@"
EOF
chmod +x "$PKG_DIR/usr/bin/aeroos-settings"

cat > "$PKG_DIR/usr/bin/aeroos-session" <<'EOF'
#!/usr/bin/env bash
export QT_STYLE_OVERRIDE=kvantum
export XDG_CURRENT_DESKTOP=AeroOS
export XDG_SESSION_TYPE=x11

xdg-user-dirs-update || true
/usr/bin/lxqt-policykit-agent &

# If OOBE is pending on an installed system, run First-Boot Setup before desktop
if [ -f /var/lib/aeroos/oobe-pending ] && [ "$(id -u)" -ne 0 ]; then
    kwin_x11 --replace &
    sleep 1
    exec aeroos-oobe
fi

kwin_x11 --replace &
sleep 1
exec aeroos-shell
EOF
chmod +x "$PKG_DIR/usr/bin/aeroos-session"

cat > "$PKG_DIR/usr/share/xsessions/aeroos.desktop" <<'EOF'
[Desktop Entry]
Name=AeroOS 2 (Liquid Glass)
Comment=AeroOS 2 Windows-inspired Liquid Glass Desktop
Exec=/usr/bin/aeroos-session
Type=Application
EOF

cat > "$PKG_DIR/usr/share/applications/aeroos-settings.desktop" <<'EOF'
[Desktop Entry]
Name=Aero Glass Studio
Comment=Customize Liquid Glass, Wallpapers, Taskbar & System Settings
Exec=/usr/bin/aeroos-settings
Icon=preferences-desktop-theme
Terminal=false
Type=Application
Categories=Settings;System;
EOF

cat > "$PKG_DIR/DEBIAN/control" <<'EOF'
Package: aeroos-liquid-shell
Version: 2.0.0
Section: x11
Priority: optional
Architecture: all
Depends: python3, python3-pyqt6, python3-pyqt6.qtsvg, qt6-svg-plugins, python3-xlib, python3-psutil, python3-pil, wmctrl, picom, lxqt-policykit, xdg-user-dirs, kwin-x11, kwin-decoration-liquidglass, aeroos-theme-liquidglass
Maintainer: AeroOS Project <dev@aeroos.org>
Description: AeroOS 2 Liquid Glass Desktop Shell & Customization Studio
 Provides the Windows-style Liquid Glass Taskbar, Start Menu, Control Center,
 Desktop Widgets, and Aero Glass Studio customization suite.
EOF

dpkg-deb --build --root-owner-group "$PKG_DIR" "$OUT_DIR/aeroos-liquid-shell_2.0.0_all.deb"
rm -rf "$PKG_DIR"
echo "Built $OUT_DIR/aeroos-liquid-shell_2.0.0_all.deb"
