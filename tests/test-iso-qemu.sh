#!/usr/bin/env bash
set -euo pipefail

ISO="/workspace/dist/AeroOS-2.5-Win7-LiquidGlass-amd64.iso"
if [ ! -f "$ISO" ]; then
    echo "ISO not found at $ISO"
    exit 1
fi

echo "=== Verifying ISO structure with xorriso ==="
xorriso -indev "$ISO" -toc

echo "=== Booting ISO in QEMU (BIOS, headless serial check) ==="
timeout 45 qemu-system-x86_64 \
    -m 2048 \
    -cdrom "$ISO" \
    -boot d \
    -nographic \
    -serial mon:stdio \
    >/tmp/qemu-boot.log 2>&1 || true

head -n 30 /tmp/qemu-boot.log || true
echo "QEMU ISO boot test completed."
