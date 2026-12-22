#!/bin/bash
# Eigenen Menüeintrag für den aktuellen Benutzer anlegen.
set -eu
cd "$(dirname "$0")/.."
dest="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
mkdir -p "$dest"
entry="$dest/dark-messiah-online.desktop"
if [[ -f "$entry" ]] && ! grep -Fxq 'X-DarkMessiahOnline=true' "$entry"; then
    echo "Fremder Menüeintrag bleibt unverändert." >&2
    exit 1
fi
tmp=$(mktemp -d)
trap 'rm -f -- "$tmp/dark-messiah-online.desktop"; rmdir "$tmp"' EXIT
cat > "$tmp/dark-messiah-online.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Dark Messiah Online
Comment=Private Zweierkampagne starten und Spielstände verwalten
Exec="$PWD/dark-messiah-online"
Icon=$PWD/docs/assets/brand/icon.png
Terminal=false
StartupWMClass=dark-messiah-online
Categories=Game;RolePlaying;
X-DarkMessiahOnline=true
EOF
desktop-file-validate "$tmp/dark-messiah-online.desktop"
install -m 644 "$tmp/dark-messiah-online.desktop" "$entry"
echo "$entry"
