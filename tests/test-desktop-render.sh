#!/usr/bin/env bash
set -euo pipefail

mkdir -p /workspace/assets/screenshots
rm -f /workspace/assets/screenshots/*.png
export DISPLAY=:99
Xvfb :99 -screen 0 1920x1080x24 &
XVFB_PID=$!
trap 'kill $XVFB_PID 2>/dev/null || true' EXIT
sleep 2

# Install our built .debs inside preview container
apt-get update -qq
dpkg -i /workspace/dist/debs/*.deb || apt-get install -f -y --no-install-recommends

export QT_STYLE_OVERRIDE=kvantum
export PYTHONPATH=/opt/aeroos/shell

dbus-run-session -- bash -c '
    openbox &
    sleep 2
    aeroos-shell >/tmp/shell.log 2>&1 &
    sleep 3
    scrot /workspace/assets/screenshots/01-desktop.png

    aeroos-settings &
    PID=$!
    sleep 2
    scrot /workspace/assets/screenshots/02-glass-studio.png
    kill "$PID" 2>/dev/null || true
    sleep 1

    python3 /opt/aeroos/installer/installer_ui.py &
    PID=$!
    sleep 2
    scrot /workspace/assets/screenshots/03-installer.png
    kill "$PID" 2>/dev/null || true
    sleep 1

    aeroos-oobe --demo &
    PID=$!
    sleep 2
    scrot /workspace/assets/screenshots/04-oobe.png
    kill "$PID" 2>/dev/null || true
    sleep 1

    aeroos-store &
    PID=$!
    sleep 2
    scrot /workspace/assets/screenshots/05-aero-store.png
    kill "$PID" 2>/dev/null || true
'
ls -lh /workspace/assets/screenshots/
cat /tmp/shell.log 2>/dev/null || true
