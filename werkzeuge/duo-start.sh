#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
if (( $# )); then
    [[ $# == 2 ]] || exit 2
    [[ ( "$1" == +map && "$2" == l00 ) || ( "$1" == +connect && "$2" =~ ^[0-9.]+:27015$ ) ]] || exit 2
fi
export STEAM_COMPAT_DATA_PATH="$PWD/privat/proton"
export STEAM_COMPAT_CLIENT_INSTALL_PATH="$HOME/.steam/debian-installation"
export SteamAppId=2100 SteamGameId=2100
test -d "$STEAM_COMPAT_DATA_PATH/pfx"
cd privat/duo
export STEAM_COMPAT_INSTALL_PATH="$PWD"
echo '13f5accca23a1cbf91ffe282bfd9147c96cb281d73efb4da3805c56652246e60  bin/engine.dll' | sha256sum -c -
exec "$STEAM_COMPAT_CLIENT_INSTALL_PATH/steamapps/common/Proton - Experimental/proton" run "$PWD/mm.exe" -insecure -nomaster -windowed -w 800 -h 600 -novid -console -condebug +sv_lan 1 +maxplayers 2 "$@"
