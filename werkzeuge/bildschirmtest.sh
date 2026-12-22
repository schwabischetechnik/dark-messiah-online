#!/bin/bash
# Nur lokale Diagnose im eigenen virtuellen X-Server.
set -euo pipefail
cd "$(dirname "$0")/.."
for tool in xvfb-run Xvfb xauth vkcube timeout; do
    command -v "$tool" >/dev/null || { echo "$tool fehlt" >&2; exit 1; }
done
unset WAYLAND_DISPLAY
export XDG_SESSION_TYPE=x11 GDK_BACKEND=x11
xvfb-run -a -s '-screen 0 1280x720x24 -nolisten tcp' bash -ec '
    timeout 25 vkcube --c 30
    echo "Vulkan-Probe beendet. Gerät in der Ausgabe prüfen."
    timeout 60 ./dark-messiah-online --test
    echo "Launcher geprüft. Proton und Spiel bleiben ungeprüft."
'
