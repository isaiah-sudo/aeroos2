#!/usr/bin/env bash
set -euo pipefail

WORK_DIR="/var/cache/aeroos-debootstrap/build"
ROOTFS="$WORK_DIR/rootfs"
ISO_DIR="$WORK_DIR/iso"
DEBS_DIR="/workspace/dist/debs"
OUT_ISO="/workspace/dist/AeroOS-2.0-LiquidGlass-amd64.iso"

cleanup() {
    set +e
    for m in dev/pts dev proc sys; do
        mountpoint -q "$ROOTFS/$m" && umount -lf "$ROOTFS/$m"
    done
}
trap cleanup EXIT

mkdir -p "$WORK_DIR" "$ROOTFS" "$ISO_DIR/live" "$ISO_DIR/boot/grub" "$DEBS_DIR"

echo "=== [1/5] Building custom AeroOS .deb packages ==="
for p in kwin-decoration-liquidglass aeroos-theme-liquidglass aeroos-liquid-shell aeroos-installer aeroos-oobe aeroos-apps; do
    bash "/workspace/packages/$p/build-deb.sh" "$DEBS_DIR"
done

echo "=== [2/5] Bootstrapping minimal Debian Trixie rootfs ==="
if [ ! -f "$ROOTFS/etc/debian_version" ]; then
    debootstrap --variant=minbase --arch=amd64 trixie "$ROOTFS" http://deb.debian.org/debian
fi

mkdir -p "$ROOTFS/opt/aeroos-repo"
cp "$DEBS_DIR/"*.deb "$ROOTFS/opt/aeroos-repo/"
(cd "$ROOTFS/opt/aeroos-repo" && dpkg-scanpackages . /dev/null | gzip -9c > Packages.gz)

cat > "$ROOTFS/etc/apt/sources.list" <<'EOF'
deb http://deb.debian.org/debian trixie main contrib non-free-firmware
deb http://deb.debian.org/debian-security trixie-security main contrib non-free-firmware
deb [trusted=yes] file:/opt/aeroos-repo ./
EOF

for m in dev proc sys; do
    mount --bind "/$m" "$ROOTFS/$m"
done
mount -t devpts devpts "$ROOTFS/dev/pts"

echo "=== [3/5] Installing kernel, X11, KWin 6 & AeroOS Liquid Glass stack ==="
chroot "$ROOTFS" /bin/bash -e <<'CHROOT_EOF'
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends \
    linux-image-amd64 live-boot systemd-sysv \
    network-manager pipewire wireplumber pulseaudio-utils \
    xserver-xorg-core xserver-xorg-input-libinput xserver-xorg-video-all xinit \
    lightdm kwin-x11 pcmanfm-qt qterminal featherpad \
    plymouth sudo bash-completion curl ca-certificates \
    grub-efi-amd64-bin grub-pc-bin efibootmgr \
    kwin-decoration-liquidglass aeroos-theme-liquidglass \
    aeroos-liquid-shell aeroos-installer aeroos-oobe aeroos-apps

# Live user setup
id -u live >/dev/null 2>&1 || useradd -m -s /bin/bash -G sudo,audio,video,netdev live
echo "live:live" | chpasswd
echo "live ALL=(ALL) NOPASSWD: ALL" > /etc/sudoers.d/live
chmod 440 /etc/sudoers.d/live

# LightDM autologin for Live ISO
mkdir -p /etc/lightdm
cat > /etc/lightdm/lightdm.conf <<'LDM'
[Seat:*]
autologin-user=live
autologin-user-timeout=0
user-session=aeroos
LDM

# KWin Liquid Glass default config
mkdir -p /etc/skel/.config /home/live/.config
cat > /etc/skel/.config/kwinrc <<'KWIN'
[org.kde.kdecoration2]
library=org.aeroos.liquidglass
theme=AeroOS Liquid Glass

[Plugins]
blurEnabled=true

[Effect-blur]
BlurStrength=12
NoiseStrength=4
KWIN
cp /etc/skel/.config/kwinrc /home/live/.config/kwinrc
chown -R live:live /home/live/.config

# OS Branding
cat > /etc/os-release <<'OSR'
PRETTY_NAME="AeroOS 2.0 (Liquid Glass)"
NAME="AeroOS"
VERSION_ID="2.0"
VERSION="2.0 (Liquid Glass)"
ID=aeroos
ID_LIKE=debian
HOME_URL="https://github.com/isaiah-sudo/aeroos2"
OSR
echo "aeroos" > /etc/hostname

apt-get clean
rm -rf /var/lib/apt/lists/*
CHROOT_EOF

cleanup

echo "=== [4/5] Compressing SquashFS ==="
cp "$ROOTFS/boot/vmlinuz-"* "$ISO_DIR/live/vmlinuz"
cp "$ROOTFS/boot/initrd.img-"* "$ISO_DIR/live/initrd"
mksquashfs "$ROOTFS" "$ISO_DIR/live/filesystem.squashfs" -comp zstd -Xcompression-level 15 -noappend

cat > "$ISO_DIR/boot/grub/grub.cfg" <<'GRUB'
set timeout=5
set default=0

menuentry "Try or Install AeroOS 2 (Liquid Glass Live Desktop)" {
    linux /live/vmlinuz boot=live components quiet splash
    initrd /live/initrd
}

menuentry "Install AeroOS 2 Directly (Windows-Style Setup)" {
    linux /live/vmlinuz boot=live components quiet splash aeroos.mode=installer
    initrd /live/initrd
}

menuentry "OEM Pre-Install Mode (Install & Shut Down for First-Boot OOBE)" {
    linux /live/vmlinuz boot=live components quiet splash aeroos.mode=oem
    initrd /live/initrd
}

menuentry "AeroOS 2 (Safe Graphics / nomodeset)" {
    linux /live/vmlinuz boot=live components nomodeset
    initrd /live/initrd
}
GRUB

echo "=== [5/5] Building Hybrid UEFI + BIOS ISO ==="
grub-mkrescue -o "$OUT_ISO" "$ISO_DIR" -- -volid "AEROOS_2_0"
sha256sum "$OUT_ISO" > "${OUT_ISO}.sha256"
ls -lh "$OUT_ISO" "${OUT_ISO}.sha256"
