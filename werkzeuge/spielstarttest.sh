#!/bin/bash
# Einzelstart ausschließlich auf der flüchtigen Kopie, ohne Steam-Menüaufruf.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ $# == 1 && $1 == vergleich ]]; then
    result=0
    for variant in warten runtime runtime-steam basis steam; do
        bash werkzeuge/spielstarttest.sh "$variant" || result=1
    done
    exit "$result"
fi
case ${1:-basis} in
    basis|steam|warten|runtime|runtime-steam|kette|bild) ;;
    *) echo "Aufruf: $0 [basis|steam|warten|runtime|runtime-steam|kette|bild|vergleich]" >&2; exit 2 ;;
esac
(( $# <= 1 )) || exit 2
for tool in bwrap xvfb-run Xvfb xauth xdotool timeout import python3 dbus-run-session; do
    command -v "$tool" >/dev/null || { echo "$tool fehlt" >&2; exit 1; }
done
bin=$(dirname "$(realpath "$(command -v Xvfb)")")
runner=$(realpath "$(command -v xvfb-run)")
apps="$HOME/.steam/debian-installation/steamapps"
common="$apps/common"
original="$common/Dark Messiah Might and Magic Single Player"
lock="$common/Proton - Experimental/dist.lock"
test -f "$lock"
test -d privat/proton/pfx
test -d "$original"
[[ $(realpath privat/duo) == "$PWD/privat/duo" ]]
umask 077
out=$(mktemp -d "$PWD/privat/startprobe.XXXXXXXX")
echo "Diagnose: $out"
echo "Variante ${1:-basis}, Quelle $PWD/privat/duo, Profilkopie aus $PWD/privat/proton" >"$out/start.log"
timeout 115 bwrap --new-session --die-with-parent --unshare-net --unshare-pid --unshare-ipc \
    3</dev/null --ro-bind / / --dev /dev --proc /proc --tmpfs /tmp --tmpfs /run \
    --tmpfs "$original" --tmpfs "$apps/compatdata/2100" --tmpfs "$apps/shadercache/2100" \
    --ro-bind /dev/null "$HOME/.steam/steam.pipe" --bind-data 3 "$lock" \
    --overlay-src "$PWD/privat/duo" --tmp-overlay /tmp/probe/privat/duo \
    --bind "$out" /tmp/report --ro-bind "$bin" /tmp/xbin --ro-bind "$runner" /tmp/xrun \
    --clearenv --setenv HOME "$HOME" --setenv USER "$(id -un)" \
    --setenv PATH /usr/bin:/bin:/tmp/xbin --setenv LANG C.UTF-8 \
    --setenv XDG_RUNTIME_DIR /tmp/runtime --setenv XDG_CACHE_HOME /tmp/cache \
    --setenv VARIANTE "${1:-basis}" --chdir "$PWD" bash -ec '
        mkdir -m700 /tmp/runtime /tmp/probe/werkzeuge
        cp -a privat/proton /tmp/probe/privat/
        cp werkzeuge/{duo-start.sh,spielstarttest.py,steamweg.py,launcher.py,spielstand.py,testkopie.py} /tmp/probe/werkzeuge/
        cd /tmp/probe
        if [[ $VARIANTE == runtime* || $VARIANTE == kette ]]; then
            export PRESSURE_VESSEL_VARIABLE_DIR=/tmp/slr
            export PRESSURE_VESSEL_FILESYSTEMS_RW=/tmp/probe
            runtime=/tmp/steamrt4
            cp -a "$HOME/.steam/debian-installation/steamapps/common/SteamLinuxRuntime_4" "$runtime"
        fi
        exec dbus-run-session -- /tmp/xrun -a -s "-screen 0 1920x1080x24 -nolisten tcp" python3 -Bu werkzeuge/spielstarttest.py
    ' >>"$out/start.log" 2>&1
