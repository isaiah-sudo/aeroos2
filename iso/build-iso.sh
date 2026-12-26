#!/usr/bin/env bash
set -euo pipefail

WORK_DIR="/var/cache/aeroos-debootstrap/build"
ROOTFS="$WORK_DIR/rootfs"
ISO_DIR="$WORK_DIR/iso"
STAMPS_DIR="/var/cache/aeroos-debootstrap/stamps"
APT_CACHE="/var/cache/aeroos-apt"
DEBS_DIR="/workspace/dist/debs"
OUT_ISO="/workspace/dist/AeroOS-3.0-LiquidGlass-amd64.iso"

cleanup() {
    set +e
    for m in dev/pts dev proc sys; do
        mountpoint -q "$ROOTFS/$m" && umount -lf "$ROOTFS/$m"
    done
}
trap cleanup EXIT

mkdir -p "$WORK_DIR" "$ROOTFS" "$ISO_DIR/live" "$ISO_DIR/boot/grub/themes/aeroos-glass" "$STAMPS_DIR" "$APT_CACHE" "$DEBS_DIR"

echo "=== [1/5] Building custom AeroOS .deb packages (with hash caching) ==="
KWIN_HASH=$(sha256sum /workspace/packages/kwin-decoration-liquidglass/* 2>/dev/null | sha256sum | awk '{print $1}')
if [ ! -f "$DEBS_DIR/kwin-decoration-liquidglass_2.0.0_amd64.deb" ] || [ "$(cat "$STAMPS_DIR/kwin.hash" 2>/dev/null || true)" != "$KWIN_HASH" ]; then
    bash /workspace/packages/kwin-decoration-liquidglass/build-deb.sh "$DEBS_DIR"
    echo "$KWIN_HASH" > "$STAMPS_DIR/kwin.hash"
fi

THEME_HASH=$(sha256sum /workspace/packages/aeroos-theme-liquidglass/* 2>/dev/null | sha256sum | awk '{print $1}')
if [ ! -f "$DEBS_DIR/aeroos-theme-liquidglass_2.0.0_all.deb" ] || [ "$(cat "$STAMPS_DIR/theme.hash" 2>/dev/null || true)" != "$THEME_HASH" ]; then
    bash /workspace/packages/aeroos-theme-liquidglass/build-deb.sh "$DEBS_DIR"
    echo "$THEME_HASH" > "$STAMPS_DIR/theme.hash"
fi

for p in aeroos-liquid-shell aeroos-installer aeroos-oobe aeroos-apps; do
    bash "/workspace/packages/$p/build-deb.sh" "$DEBS_DIR"
done

echo "=== [2/5] Bootstrapping / reusing cached Debian Trixie rootfs ==="
if [ ! -f "$ROOTFS/etc/debian_version" ]; then
    debootstrap --variant=minbase --arch=amd64 trixie "$ROOTFS" http://deb.debian.org/debian
fi

# Fast dpkg & apt settings (eliminates WSL2 fsync stalls)
mkdir -p "$ROOTFS/etc/dpkg/dpkg.cfg.d" "$ROOTFS/etc/apt/apt.conf.d" "$ROOTFS/etc/initramfs-tools/conf.d"
echo "force-unsafe-io" > "$ROOTFS/etc/dpkg/dpkg.cfg.d/01-fast-nosync"
cat > "$ROOTFS/etc/apt/apt.conf.d/99fast" <<'EOF'
Acquire::Queue-Mode "access";
Acquire::Retries "3";
Dpkg::Use-Pty "0";
EOF
echo "COMPRESS=zstd" > "$ROOTFS/etc/initramfs-tools/conf.d/fast-zstd.conf"

# Sync persistent APT cache into chroot
mkdir -p "$ROOTFS/var/cache/apt/archives"
cp -n "$APT_CACHE/"*.deb "$ROOTFS/var/cache/apt/archives/" 2>/dev/null || true

mkdir -p "$ROOTFS/opt/aeroos-repo"
cp "$DEBS_DIR/"*.deb "$ROOTFS/opt/aeroos-repo/"
(cd "$ROOTFS/opt/aeroos-repo" && dpkg-scanpackages . /dev/null | gzip -9c > Packages.gz)

cat > "$ROOTFS/etc/apt/sources.list" <<'EOF'
deb http://deb.debian.org/debian trixie main contrib non-free-firmware
deb http://deb.debian.org/debian-security trixie-security main contrib non-free-firmware
deb [trusted=yes] file:/opt/aeroos-repo ./
EOF

cp /etc/resolv.conf "$ROOTFS/etc/resolv.conf"
for m in dev proc sys; do
    mountpoint -q "$ROOTFS/$m" || mount --bind "/$m" "$ROOTFS/$m"
done
mountpoint -q "$ROOTFS/dev/pts" || mount -t devpts devpts "$ROOTFS/dev/pts"

echo "=== [3/5] Installing kernel, Windows 7 Liquid Glass, Firefox, VLC & everyday apps (eatmydata) ==="
chroot "$ROOTFS" /bin/bash -e <<'CHROOT_EOF'
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends eatmydata zstd

eatmydata apt-get install -y --no-install-recommends \
    linux-image-amd64 live-boot systemd-sysv \
    network-manager network-manager-gnome pipewire wireplumber pulseaudio-utils pavucontrol-qt \
    xserver-xorg-core xserver-xorg-input-libinput xserver-xorg-video-all xinit \
    lightdm kwin-x11 kwin-style-breeze qt-style-kvantum-themes picom wmctrl xdotool x11-xserver-utils procps \
    qt6-svg-plugins libqt6svg6 python3-pyqt6.qtsvg papirus-icon-theme hicolor-icon-theme \
    pcmanfm-qt qterminal featherpad firefox-esr vlc galculator lximage-qt \
    xarchiver unzip p7zip-full lxqt-policykit xdg-utils xdg-user-dirs \
    plymouth plymouth-themes sudo bash-completion curl ca-certificates \
    grub-efi-amd64-bin grub-pc-bin efibootmgr \
    kwin-decoration-liquidglass aeroos-theme-liquidglass \
    aeroos-liquid-shell aeroos-installer aeroos-oobe aeroos-apps

# Reinstall local custom .debs if version unchanged
eatmydata apt-get install -y --reinstall --no-install-recommends \
    kwin-decoration-liquidglass aeroos-theme-liquidglass \
    aeroos-liquid-shell aeroos-installer aeroos-oobe aeroos-apps

# Set animated Plymouth boot splash
plymouth-set-default-theme -R aeroos-glass || true

# Live user setup
id -u live >/dev/null 2>&1 || useradd -m -s /bin/bash -G sudo,audio,video,netdev live
echo "live:live" | chpasswd
echo "live ALL=(ALL) NOPASSWD: ALL" > /etc/sudoers.d/live
chmod 440 /etc/sudoers.d/live
su - live -c "xdg-user-dirs-update" || true

# LightDM autologin for Live ISO
mkdir -p /etc/lightdm
cat > /etc/lightdm/lightdm.conf <<'LDM'
[Seat:*]
autologin-user=live
autologin-user-timeout=0
user-session=aeroos
LDM

# Kvantum SVG & unified dark config
if [ -f /usr/share/Kvantum/KvMojave/KvMojave.svg ] && [ ! -f /usr/share/Kvantum/AeroLiquidGlass/AeroLiquidGlass.svg ]; then
    cp /usr/share/Kvantum/KvMojave/KvMojave.svg /usr/share/Kvantum/AeroLiquidGlass/AeroLiquidGlass.svg
fi
echo "QT_STYLE_OVERRIDE=kvantum" >> /etc/environment

# KWin Liquid Glass default config + QTerminal dark glass config
mkdir -p /etc/skel/.config/qterminal.org /home/live/.config/qterminal.org
cat > /etc/skel/.config/kwinrc <<'KWIN'
[org.kde.kdecoration2]
library=org.aeroos.liquidglass

[Plugins]
blurEnabled=true
KWIN
cat > /etc/skel/.config/qterminal.org/qterminal.ini <<'QTERM'
[General]
ApplicationTransparency=15
Borderless=false
colorScheme=BreezeModified
fontFamily=DejaVu Sans Mono
fontSize=11
QTERM
cp -r /etc/skel/.config/* /home/live/.config/
chown -R live:live /home/live/.config

# OS Branding
cat > /etc/os-release <<'OSR'
PRETTY_NAME="AeroOS 2.5 (Windows 7 Liquid Glass)"
NAME="AeroOS"
VERSION_ID="2.5"
VERSION="2.5 (Windows 7 Liquid Glass)"
ID=aeroos
ID_LIKE=debian
HOME_URL="https://github.com/isaiah-sudo/aeroos2"
OSR
echo "aeroos" > /etc/hostname
CHROOT_EOF

# Save downloaded .debs back to persistent volume, then clean chroot cache
cp -n "$ROOTFS/var/cache/apt/archives/"*.deb "$APT_CACHE/" 2>/dev/null || true
rm -rf "$ROOTFS/var/cache/apt/archives/"*.deb "$ROOTFS/var/lib/apt/lists/"*

cleanup

echo "=== [4/5] Fast Multi-Core SquashFS (zstd level 3) ==="
cp "$ROOTFS/boot/vmlinuz-"* "$ISO_DIR/live/vmlinuz"
cp "$ROOTFS/boot/initrd.img-"* "$ISO_DIR/live/initrd"
mksquashfs "$ROOTFS" "$ISO_DIR/live/filesystem.squashfs" -comp zstd -Xcompression-level 3 -processors "$(nproc)" -noappend

cp -r "$ROOTFS/usr/share/grub/themes/aeroos-glass/"* "$ISO_DIR/boot/grub/themes/aeroos-glass/" 2>/dev/null || true

cat > "$ISO_DIR/boot/grub/grub.cfg" <<'GRUB'
set timeout=3
set default=0

insmod all_video
insmod gfxterm
insmod png
set gfxmode=1920x1080,1280x800,auto
terminal_output gfxterm
set theme=/boot/grub/themes/aeroos-glass/theme.txt

menuentry "Start AeroOS 2.5 (Windows 7 Liquid Glass)" {
    linux /live/vmlinuz boot=live components quiet splash loglevel=0 systemd.show_status=false rd.systemd.show_status=false rd.udev.log_level=0 udev.log_priority=0 vt.global_cursor_default=0 plymouth.ignore-serial-consoles
    initrd /live/initrd
}

menuentry "Install AeroOS 2.5 to Hard Drive (Windows-Style Setup)" {
    linux /live/vmlinuz boot=live components quiet splash loglevel=0 systemd.show_status=false vt.global_cursor_default=0 aeroos.mode=installer
    initrd /live/initrd
}

menuentry "OEM Pre-Install Mode (Install & Shut Down for First-Boot OOBE)" {
    linux /live/vmlinuz boot=live components quiet splash loglevel=0 systemd.show_status=false vt.global_cursor_default=0 aeroos.mode=oem
    initrd /live/initrd
}

menuentry "AeroOS 2.5 (Safe Graphics)" {
    linux /live/vmlinuz boot=live components nomodeset quiet splash
    initrd /live/initrd
}
GRUB

echo "=== [5/5] Building Hybrid UEFI + BIOS ISO ==="
grub-mkrescue -o "$OUT_ISO" "$ISO_DIR" -- -volid "AEROOS_2_5"
sha256sum "$OUT_ISO" > "${OUT_ISO}.sha256"
ls -lh "$OUT_ISO" "${OUT_ISO}.sha256"
