#!/bin/bash
# Launch the Home Pod panel (Wayland/labwc). Used by the labwc autostart and for manual restarts.
export WAYLAND_DISPLAY=wayland-0
export XDG_RUNTIME_DIR=/run/user/$(id -u)
export GDK_BACKEND=wayland
cd "$(dirname "$(readlink -f "$0")")"
exec python3 panel.py >> "${HOMEPOD_LOG:-$HOME/homepod-panel.log}" 2>&1
