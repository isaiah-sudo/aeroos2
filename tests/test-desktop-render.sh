#!/usr/bin/env bash
set -euo pipefail

mkdir -p /workspace/assets/screenshots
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
    sleep 1
    aeroos-shell &
    sleep 3
    scrot /workspace/assets/screenshots/01-desktop.png

    aeroos-settings &
    sleep 2
    scrot /workspace/assets/screenshots/02-glass-studio.png
    pkill -f settings_studio.py || true

    python3 /opt/aeroos/installer/installer_ui.py &
    sleep 2
    scrot /workspace/assets/screenshots/03-installer.png
    pkill -f installer_ui.py || true

    aeroos-oobe --demo &
    sleep 2
    scrot /workspace/assets/screenshots/04-oobe.png
    pkill -f oobe_ui.py || true

    aeroos-store &
    sleep 2
    scrot /workspace/assets/screenshots/05-aero-store.png
    pkill -f aero_store.py || true
'
ls -lh /workspace/assets/screenshots/
