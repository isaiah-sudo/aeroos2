#!/usr/bin/env bash
set -euo pipefail

SRC_DIR="$(cd "$(dirname "$0")" && pwd)"
OUT_DIR="${1:-/workspace/dist/debs}"
PKG_DIR="/tmp/pkg-aeroos-theme"
ASSETS_DIR="/tmp/aeroos-theme-assets"

rm -rf "$PKG_DIR" "$ASSETS_DIR"
mkdir -p "$PKG_DIR/DEBIAN" "$OUT_DIR"

python3 "$SRC_DIR/generate_assets.py" "$ASSETS_DIR"

# Wallpapers & icons
mkdir -p "$PKG_DIR/usr/share/wallpapers/aeroos" \
         "$PKG_DIR/usr/share/icons/hicolor/256x256/apps" \
         "$PKG_DIR/usr/share/plymouth/themes/aeroos-glass" \
         "$PKG_DIR/usr/share/Kvantum/AeroLiquidGlass" \
         "$PKG_DIR/usr/share/themes/AeroLiquidGlass/gtk-3.0" \
         "$PKG_DIR/usr/share/themes/AeroLiquidGlass/gtk-4.0"

cp "$ASSETS_DIR/wallpapers/"*.jpg "$PKG_DIR/usr/share/wallpapers/aeroos/"
cp "$ASSETS_DIR/icons/aeroos-emblem.png" "$PKG_DIR/usr/share/icons/hicolor/256x256/apps/aeroos.png"
cp "$ASSETS_DIR/plymouth/"*.png "$PKG_DIR/usr/share/plymouth/themes/aeroos-glass/"
mkdir -p "$PKG_DIR/usr/share/grub/themes/aeroos-glass"
cp "$ASSETS_DIR/grub/grub-bg.png" "$PKG_DIR/usr/share/grub/themes/aeroos-glass/grub-bg.png"

cat > "$PKG_DIR/usr/share/grub/themes/aeroos-glass/theme.txt" <<'EOF'
title-text: ""
desktop-image: "grub-bg.png"
desktop-color: "#060a16"
terminal-font: "Unifont Regular 16"

+ boot_menu {
    left = 25%
    top = 38%
    width = 50%
    height = 38%
    item_font = "Unifont Regular 16"
    item_color = "#cbd5e1"
    selected_item_color = "#ffffff"
    item_height = 40
    item_padding = 10
    item_spacing = 8
}

+ label {
    top = 24%
    left = 0
    width = 100%
    align = "center"
    text = "AeroOS 2.5 — Windows 7 Liquid Glass Edition"
    color = "#e0f2fe"
}
EOF

# Plymouth boot splash theme
cat > "$PKG_DIR/usr/share/plymouth/themes/aeroos-glass/aeroos-glass.plymouth" <<'EOF'
[Plymouth Theme]
Name=AeroOS Liquid Glass
Description=AeroOS 2 Liquid Glass Boot Splash
ModuleName=script

[script]
ImageDir=/usr/share/plymouth/themes/aeroos-glass
ScriptFile=/usr/share/plymouth/themes/aeroos-glass/aeroos-glass.script
EOF

cat > "$PKG_DIR/usr/share/plymouth/themes/aeroos-glass/aeroos-glass.script" <<'EOF'
bg_img = Image("bg.png");
bg_sprite = Sprite(bg_img.Scale(Window.GetWidth(), Window.GetHeight()));
bg_sprite.SetZ(-10);

for (i = 0; i < 24; i++) {
    idx = i < 10 ? "0" + i : "" + i;
    logo_frames[i] = Image("logo_" + idx + ".png");
}
for (i = 0; i < 36; i++) {
    idx = i < 10 ? "0" + i : "" + i;
    spin_frames[i] = Image("spinner_" + idx + ".png");
}

logo_sprite = Sprite(logo_frames[0]);
logo_sprite.SetX(Window.GetWidth() / 2 - 110);
logo_sprite.SetY(Window.GetHeight() / 2 - 150);

spin_sprite = Sprite(spin_frames[0]);
spin_sprite.SetX(Window.GetWidth() / 2 - 36);
spin_sprite.SetY(Window.GetHeight() / 2 + 85);

tick = 0;
fun refresh_callback() {
    tick++;
    logo_sprite.SetImage(logo_frames[Math.Int(tick / 2) % 24]);
    spin_sprite.SetImage(spin_frames[tick % 36]);
}
Plymouth.SetRefreshFunction(refresh_callback);
EOF

# Kvantum Liquid Glass Qt6 Theme
cat > "$PKG_DIR/usr/share/Kvantum/AeroLiquidGlass/AeroLiquidGlass.kvconfig" <<'EOF'
[%General]
author=AeroOS Project
comment=iOS 26-inspired Liquid Glass theme for Qt6
x11drag=menubar_and_primary_toolbar
alt_mnemonic=true
left_tabs=false
attach_active_tab=true
mirror_doc_tabs=true
group_toolbar_buttons=false
toolbar_item_spacing=4
toolbar_interior_spacing=4
spread_progressbar=true
composite=true
menu_shadow_depth=7
spread_menuitems=true
tooltip_shadow_depth=6
splitter_width=2
scroll_width=10
scroll_arrows=false
scroll_min_extent=36
slider_width=4
slider_handle_width=18
slider_handle_length=18
tickless_slider_handle_size=18
menubar_mouse_tracking=true
toolbutton_style=0
double_click=false
translucent_windows=true
blurring=true
popup_blurring=true
vertical_spin_indicators=false
spin_button_width=16
fill_rubberband=false
merge_menubar_with_toolbar=true
small_icon_size=16
large_icon_size=32
button_icon_size=16
toolbar_icon_size=22
combo_as_lineedit=true
animate_states=true
button_contents_shift=false
scrollbar_in_view=true
transient_scrollbar=true
transient_groove=true
dialog_button_layout=0
layout_spacing=6
layout_margin=8
no_window_pattern=true
opaque=kwin,vlc,obs

[GeneralColors]
window.color=#0f172aCC
base.color=#141e33BF
alt.base.color=#1a2742BF
button.color=#253554CC
light.color=#384d73
mid.light.color=#2a3b5c
dark.color=#090e1a
mid.color=#121c30
highlight.color=#3b82f6
inactive.highlight.color=#2563eb
text.color=#f1f5f9
window.text.color=#f8fafc
button.text.color=#f8fafc
disabled.text.color=#64748b
tooltip.text.color=#f8fafc
highlight.text.color=#ffffff
link.color=#60a5fa
link.visited.color=#a78bfa
progress.indicator.text.color=#ffffff
EOF

# GTK 3 & GTK 4 Liquid Glass CSS (complete dark standardization)
cat > "$PKG_DIR/usr/share/themes/AeroLiquidGlass/gtk-3.0/gtk.css" <<'EOF'
window, dialog, .background, box, stack, paned, scrolledwindow, viewport {
    background-color: #0f172a;
    color: #f1f5f9;
}
treeview, list, row, .view {
    background-color: #131d33;
    color: #f1f5f9;
}
treeview:selected, list row:selected, .view:selected {
    background-color: #2563eb;
    color: #ffffff;
}
headerbar, .titlebar, menubar, toolbar {
    background: linear-gradient(180deg, #1e2d4a, #141e33);
    border-bottom: 1px solid rgba(255, 255, 255, 0.14);
    color: #f8fafc;
}
menu, .menu, popover {
    background-color: #141e33;
    border: 1px solid rgba(255, 255, 255, 0.18);
    color: #f8fafc;
}
menuitem:hover {
    background-color: #2563eb;
    color: #ffffff;
}
button {
    background-color: rgba(255, 255, 255, 0.10);
    border: 1px solid rgba(255, 255, 255, 0.18);
    border-radius: 8px;
    color: #f8fafc;
    padding: 6px 12px;
}
button:hover {
    background-color: rgba(59, 130, 246, 0.40);
    border-color: rgba(147, 197, 253, 0.65);
}
entry, combobox, spinbutton {
    background-color: #17233b;
    border: 1px solid rgba(255, 255, 255, 0.18);
    border-radius: 8px;
    color: #f8fafc;
}
notebook tab {
    background-color: #131d33;
    color: #cbd5e1;
    padding: 6px 12px;
}
notebook tab:checked {
    background-color: #1e2d4a;
    color: #ffffff;
    border-bottom: 2px solid #38bdf8;
}
EOF
cp "$PKG_DIR/usr/share/themes/AeroLiquidGlass/gtk-3.0/gtk.css" "$PKG_DIR/usr/share/themes/AeroLiquidGlass/gtk-4.0/gtk.css"

mkdir -p "$PKG_DIR/etc/gtk-3.0" "$PKG_DIR/etc/gtk-4.0" "$PKG_DIR/etc/xdg/Kvantum" "$PKG_DIR/etc/firefox-esr"
cat > "$PKG_DIR/etc/gtk-3.0/settings.ini" <<'EOF'
[Settings]
gtk-theme-name=AeroLiquidGlass
gtk-icon-theme-name=Papirus-Dark
gtk-font-name=Inter 10
gtk-application-prefer-dark-theme=1
EOF
cp "$PKG_DIR/etc/gtk-3.0/settings.ini" "$PKG_DIR/etc/gtk-4.0/settings.ini"

cat > "$PKG_DIR/etc/xdg/Kvantum/kvantum.kvconfig" <<'EOF'
[General]
theme=AeroLiquidGlass
EOF

cat > "$PKG_DIR/etc/firefox-esr/aeroos.js" <<'EOF'
pref("ui.systemUsesDarkTheme", 1);
pref("browser.startup.homepage", "about:home");
pref("browser.shell.checkDefaultBrowser", false);
EOF

cat > "$PKG_DIR/DEBIAN/control" <<'EOF'
Package: aeroos-theme-liquidglass
Version: 2.0.0
Section: x11
Priority: optional
Architecture: all
Depends: qt-style-kvantum, papirus-icon-theme, fonts-inter
Maintainer: AeroOS Project <dev@aeroos.org>
Description: AeroOS 2 Liquid Glass theme, 4K wallpapers, Kvantum, GTK & Plymouth
 Provides 4K procedural Liquid Glass wallpapers, Kvantum Qt6 translucent
 configuration, GTK3/4 glass CSS, and Plymouth boot splash.
EOF

dpkg-deb --build --root-owner-group "$PKG_DIR" "$OUT_DIR/aeroos-theme-liquidglass_2.0.0_all.deb"
rm -rf "$PKG_DIR" "$ASSETS_DIR"
echo "Built $OUT_DIR/aeroos-theme-liquidglass_2.0.0_all.deb"
