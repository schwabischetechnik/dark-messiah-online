#!/bin/bash
# Nur Fensternachweis, keine Eingabe an Steam oder das Spiel.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ ${1:-} == --paar ]]; then
    # Zwei unabhängige Namensräume. Nur die Ausgaben gehen an den Elternprozess.
    logs=$(mktemp -d)
    trap 'rm -f "$logs/host" "$logs/gast"; rmdir "$logs"' EXIT
    DM_PAAR=1 bash werkzeuge/modfenstertest.sh >"$logs/host" 2>&1 &
    host=$!
    DM_PAAR=1 bash werkzeuge/modfenstertest.sh >"$logs/gast" 2>&1 &
    gast=$!
    result=0
    wait "$host" || result=1
    wait "$gast" || result=1
    cat "$logs/host" "$logs/gast"
    (( result == 0 )) || exit 1
    awk '/^Sichtbar / {
        if ($4 == "" || seen[$4]++) exit 1
        if (++n == 1 || $2 > start) start=$2
        if (n == 1 || $3 < ende) ende=$3
    } END {
        if (n != 2 || ende <= start) exit 1
        print "Überschneidung in ms:", ende - start
    }' "$logs/host" "$logs/gast" ||
        { echo "Keine Überschneidung getrennter Sitzungen nachgewiesen" >&2; exit 1; }
    echo "Beide Mod-Fenster zeitgleich erkannt. Kein Spielbeitritt geprüft."
    exit 0
fi
(( $# == 0 )) || exit 2
for tool in bwrap xvfb-run Xvfb xauth xdotool timeout; do
    command -v "$tool" >/dev/null || { echo "$tool fehlt" >&2; exit 1; }
done
test -d privat/proton/pfx
test -d privat/duo
bin=$(dirname "$(realpath "$(command -v Xvfb)")")
runner=$(realpath "$(command -v xvfb-run)")
lock="$HOME/.steam/debian-installation/steamapps/common/Proton - Experimental/dist.lock"
test -f "$lock"
timeout 115 bwrap --die-with-parent --unshare-net --unshare-pid --unshare-ipc \
    3</dev/null \
    --ro-bind / / --dev /dev --proc /proc --tmpfs /tmp --tmpfs /run \
    --bind-data 3 "$lock" \
    --ro-bind "$bin" /tmp/xbin --ro-bind "$runner" /tmp/xrun \
    --clearenv --setenv HOME "$HOME" --setenv USER "$(id -un)" \
    --setenv DM_PAAR "${DM_PAAR:-0}" \
    --setenv PATH /tmp/xbin:/usr/bin:/bin --setenv LANG C.UTF-8 \
    --setenv XDG_RUNTIME_DIR /tmp/runtime --setenv XDG_CACHE_HOME /tmp/cache \
    --chdir "$PWD" bash -ec '
        mkdir -m700 /tmp/runtime /tmp/probe
        cd /tmp/probe
        mkdir privat werkzeuge
        cp -a "$OLDPWD/privat/proton" privat/
        ln -s "$OLDPWD/privat/duo" privat/duo
        cp "$OLDPWD/werkzeuge/duo-start.sh" werkzeuge/
        exec /tmp/xrun -a -s "-screen 0 1920x1080x24 -nolisten tcp" bash -s
    ' <<'CHECK'
set -eu
bash werkzeuge/duo-start.sh </dev/null &
pid=$!
for ((i=0;i<75;i++)); do
    kill -0 "$pid" || break
    if windows=$(xdotool search --onlyvisible --name . getwindowname %@); then
        echo "$windows"
        if grep -Fxq 'Dark Messiah Mod Launcher' <<<"$windows"; then
            if [[ $DM_PAAR == 1 ]]; then
                start=$(date +%s%3N)
                for ((j=0;j<15;j++)); do
                    sleep 1
                    xdotool search --onlyvisible --name '^Dark Messiah Mod Launcher$' >/dev/null
                done
                echo "Sichtbar $start $(date +%s%3N) $(readlink /proc/self/ns/pid)"
            fi
            echo "Mod-Fenster sichtbar. Kein Spielbeitritt geprüft."
            exit 0
        fi
    fi
    sleep 1
done
echo "Mod-Fenster nicht erkannt" >&2
exit 1
CHECK
