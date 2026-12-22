#!/bin/bash
# Jeder Test bekommt einen eigenen Namensraum ohne Zugang zum Heimnetz.
set -euo pipefail
cd "$(dirname "$0")"
exec unshare --user --map-root-user --net bash -euo pipefail -s -- "${1:-64}" <<'LAB'
[[ $(id -u) == 0 && $(ip -o link show | wc -l) == 1 ]]
umask 077
tmp=$(mktemp -d /tmp/dmduo.XXXXXXXX)
pids=()
cleanup() {
    for pid in "${pids[@]}"; do kill "$pid" 2>/dev/null || true; done
    wait || true
    rm -rf -- "$tmp"
}
trap cleanup EXIT
port=51820
nodes=(1 2 3)
if [[ $1 == 64-nat ]]; then
    port=51821
    nodes+=(4)
    set -- 64
fi
case "$1" in
    64|66|44|46) ;;
    *) echo "Modus: 64, 64-nat, 66, 44 oder 46" >&2; exit 2 ;;
esac
echo "Host IPv${1:0:1}, Gast IPv${1:1:1}"
host_ip=192.0.2.1
guest_ip=192.0.2.5
if [[ $1 == 6? ]]; then host_ip=2001:db8:1::1; fi
if [[ $1 == ?6 ]]; then guest_ip=2001:db8:2::1; fi
dir="$tmp/zugang"
iface=dmduo
if [[ $port == 51821 ]]; then
    iface=wg0
    python3 profile_erstellen.py "$host_ip" "$dir" --gast-server "$guest_ip" --ipv4-port "$port" --wg0
    sed -i "s|/etc/nftables.d/dmduo.nft|$dir/dmduo.nft|" "$dir/wg0.conf"
else
    python3 profile_erstellen.py "$host_ip" "$dir" --gast-server "$guest_ip"
    cp dmduo.nft "$dir/"
    sed -i "s|/etc/wireguard/dmduo.nft|$dir/dmduo.nft|" "$dir/dmduo.conf"
fi
for n in "${nodes[@]}"; do
    unshare --net bash -c 'ip link set lo up; touch "$1"; exec sleep 90' _ "$tmp/$n" &
    pids+=("$!")
    for _ in {1..100}; do [[ -e "$tmp/$n" ]] && break; sleep .02; done
    [[ -e "$tmp/$n" ]]
done
server() { nsenter -t "${pids[0]}" -n -- "$@"; }
hostpc() { nsenter -t "${pids[1]}" -n -- "$@"; }
gastpc() { nsenter -t "${pids[2]}" -n -- "$@"; }
for n in 1 2; do
    ip link add "s$n" type veth peer name "p$n"
    ip link set "s$n" netns "${pids[0]}"
    ip link set "p$n" netns "${pids[$n]}"
    server ip link set "s$n" up
    nsenter -t "${pids[$n]}" -n -- ip link set "p$n" up
done
if [[ $1 == 6? ]]; then
    server ip -6 addr add "$host_ip/64" dev s1 nodad
    hostpc ip -6 addr add 2001:db8:1::2/64 dev p1 nodad
    [[ -z $(hostpc ip -4 addr show dev p1) ]]
else
    server ip addr add "$host_ip/30" dev s1
    hostpc ip addr add 192.0.2.2/30 dev p1
fi
if [[ $1 == ?6 ]]; then
    server ip -6 addr add "$guest_ip/64" dev s2 nodad
    gastpc ip -6 addr add 2001:db8:2::2/64 dev p2 nodad
    [[ -z $(gastpc ip -4 addr show dev p2) ]]
else
    if [[ $port == 51821 ]]; then
        router() { nsenter -t "${pids[3]}" -n -- "$@"; }
        server ip link set s2 netns "${pids[3]}"
        router ip link set s2 up
        router ip addr add "$guest_ip/30" dev s2
        router ip link add lan type veth peer name vm
        router ip link set vm netns "${pids[0]}"
        router ip addr add 198.51.100.1/30 dev lan
        router ip link set lan up
        server ip addr add 198.51.100.2/30 dev vm
        server ip link set vm up
        server ip route add default via 198.51.100.1
        router sysctl -q -w net.ipv4.ip_forward=1
        router nft 'add table ip lab'
        router nft 'add chain ip lab incoming { type nat hook prerouting priority dstnat; }'
        router nft 'add rule ip lab incoming iifname "s2" ip daddr 192.0.2.5 udp dport 51821 counter dnat to 198.51.100.2:51820'
        echo "Gast über IPv4-DNAT 51821 auf 51820"
    else
        server ip addr add "$guest_ip/30" dev s2
    fi
    gastpc ip addr add 192.0.2.6/30 dev p2
fi
server sysctl -q -w net.ipv4.ip_forward=1
if [[ $iface == wg0 ]]; then
    server nft 'add table inet filter'
    server nft 'add chain inet filter forward { type filter hook forward priority filter; policy drop; }'
    server nft 'add rule inet filter forward iifname "wg0" oifname "wg0" ip saddr 10.77.42.0/24 ip daddr 10.77.42.0/24 accept'
    server nft -f "$dir/dmduo.nft"
fi
server wg-quick up "$dir/$iface.conf"
hostpc wg-quick up "$dir/dmhost.conf"
gastpc wg-quick up "$dir/dmgast.conf"
hostpc python3 -u - "$tmp/ready" <<'PY' &
import selectors, socket, sys
from pathlib import Path
sel = selectors.DefaultSelector()
for port in (27015, 27016):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("10.77.42.2", port))
    sel.register(sock, selectors.EVENT_READ)
Path(sys.argv[1]).touch()
while True:
    events = sel.select(12)
    if not events:
        break
    for key, _ in events:
        data, peer = key.fileobj.recvfrom(2048)
        key.fileobj.sendto(data, peer)
PY
echo_pid=$!
pids+=("$echo_pid")
for _ in {1..100}; do [[ -e "$tmp/ready" ]] && break; sleep .02; done
[[ -e "$tmp/ready" ]]
probe() {
    gastpc python3 - "$@" <<'PY'
import os, socket, sys
port, allowed = int(sys.argv[1]), int(sys.argv[2])
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.settimeout(.2)
sock.connect(("10.77.42.2", port))
for _ in range(25 if allowed else 5):
    payload = os.urandom(1200)
    sock.send(payload)
    try:
        reply = sock.recv(2048)
    except socket.timeout:
        continue
    if reply != payload or not allowed:
        sys.exit("Unerwartete Antwort")
    print("OK: 1200 Byte hin und zurück", port)
    break
else:
    if allowed:
        sys.exit("Keine Antwort vom Host")
    print("OK: Keine Antwort", port)
PY
}
probe 27015 1
# Optional auch den Launcher prüfen, wenn das Serverpaket im Gesamtprojekt liegt.
if [[ -f ../werkzeuge/launcher.py ]]; then
    for node in hostpc gastpc; do
        role=host
        if [[ $node == gastpc ]]; then role=gast; fi
        "$node" python3 -B - "$role" "$tmp" <<'PROBE'
from pathlib import Path
import sys
sys.path.insert(0, "../werkzeuge")
import launcher
launcher.PRIVATE = Path(sys.argv[2])
report = launcher.connection(dict(launcher.DEFAULTS, rolle=sys.argv[1], netz="relay"))
print(report)
if report["profil"] != "passende Adressen" or not report["route"] or report["handshake_sekunden"] is None:
    sys.exit("Launcher erkennt die Laborverbindung nicht")
PROBE
    done
fi
if [[ -f ../werkzeuge/duosync.py ]]; then
    # Zwei getrennte Prozesse, temporäre Zertifikate, synthetische Spielstände.
    mkdir -p "$tmp/werkzeuge" "$tmp/privat/duo/mm/SAVE"
    cp ../werkzeuge/{duosync,spielstand,gastnetz}.py "$tmp/werkzeuge/"
    sync="$tmp/werkzeuge/duosync.py"
    pair="$tmp/privat/duosync"
    python3 -B "$sync" einrichten
    nsenter -t "${pids[1]}" -n -- python3 -Bu "$sync" host >"$tmp/host.log" 2>&1 &
    host_pid=$!
    pids+=("$host_pid")
    for _ in {1..100}; do grep -q 'Host bereit' "$tmp/host.log" && break; sleep .05; done
    grep -q 'Host bereit' "$tmp/host.log"
    count=0
    for slots in 12 21; do
        count=$((count+1))
        PYTHONPATH=../werkzeuge python3 -B - "$tmp" "$slots" <<'SAVE'
from test_launcher import sample
from pathlib import Path
import sys
(Path(sys.argv[1]) / "privat/duo/mm/SAVE/auto.sav").write_bytes(sample(list(map(int, sys.argv[2]))))
SAVE
        for _ in {1..80}; do
            grep -q 'Host gesichert' "$tmp/host.log" && [[ $(grep -c 'Host gesichert' "$tmp/host.log") == $count ]] && break
            sleep .05
        done
    done
    # Ein Gast mit anderem Zertifikat darf trotz Tunnel keinen Stand erhalten.
    mkdir "$tmp/fremder-gast"
    cp "$pair/gast/"{partner.pem,spielstand.py,duosync.py} "$tmp/fremder-gast/"
    openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -days 1 \
        -subj /CN=duo-gast -keyout "$tmp/fremder-gast/privat.key" -out "$tmp/fremder-gast/eigen.pem"
    if gastpc timeout 10 python3 -B "$tmp/fremder-gast/duosync.py" gast --einmal; then
        exit 1
    fi
    [[ ! -d "$tmp/fremder-gast/staende" || -z $(ls -A "$tmp/fremder-gast/staende") ]]
    for _ in {1..60}; do grep -q 'Abgleich abgebrochen' "$tmp/host.log" && break; sleep .05; done
    grep -q 'CERTIFICATE_VERIFY_FAILED'  "$tmp/host.log" || grep -q 'certificate verify failed' "$tmp/host.log"
    echo "OK: Fremdes Gastzertifikat abgewiesen"
    for _ in 1 2; do
        gastpc timeout 10 python3 -B "$pair/gast/duosync.py" gast --einmal
    done
    diff -r "$pair/host/staende" "$pair/gast/staende"
    [[ $(grep -c 'Gast bestätigt' "$tmp/host.log") == 2 ]]
    echo "OK: Zwei Versionen über TLS, Wiederholung ohne Duplikate"
fi
probe 27016 0
server nft list chain inet dmduo forward | grep -Eq "iifname \"$iface\" counter packets [1-9]"
wg genkey > "$tmp/fremd"
gastpc wg set dmgast private-key "$tmp/fremd"
echo "Unbekannter Schlüssel"
probe 27015 0
gastpc wg-quick down "$dir/dmgast.conf"
gastpc wg-quick up "$dir/dmgast.conf"
probe 27015 1
server wg-quick down "$dir/$iface.conf"
if [[ $iface == wg0 ]]; then
    server nft list table inet dmduo >/dev/null
    echo "OK: Dauerhafte Tabelle bleibt nach wg0-Stopp bestehen"
    exit 0
fi
[[ -z $(server nft list tables | grep 'inet dmduo' || true) ]]
echo "OK: Relay gestoppt und Filter entfernt"
LAB
