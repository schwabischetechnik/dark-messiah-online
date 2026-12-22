#!/usr/bin/env python3
"""Erzeugt drei private WireGuard-Profile für eine einzelne Partie."""
import argparse
import ipaddress
import os
from pathlib import Path
import subprocess


def keypair():
    private = subprocess.check_output(["wg", "genkey"], text=True)
    public = subprocess.check_output(["wg", "pubkey"], input=private, text=True)
    return private.strip(), public.strip()


def endpoint(value):
    address = ipaddress.ip_address(value)
    if getattr(address, "scope_id", None) is not None:
        raise ValueError("Keine Zonen-ID für den öffentlichen Server")
    return f"[{address}]" if address.version == 6 else str(address)


def generate(directory, address, guest_address=None, ipv4_port=51820, wg0=False):
    if not 1 <= ipv4_port <= 65535:
        raise ValueError("Ungültiger IPv4-Port")
    endpoints = {}
    for local, value in ((2, address), (3, guest_address or address)):
        port = ipv4_port if ipaddress.ip_address(value).version == 4 else 51820
        endpoints[local] = f"{endpoint(value)}:{port}"
    directory.mkdir(mode=0o700, exist_ok=False)
    server, host, guest = keypair(), keypair(), keypair()

    def write(name, content):
        with (directory / name).open("x") as stream:
            stream.write(content)

    if wg0:
        # Eigene Tabelle dauerhaft im Include der VM. Auch PreUp lädt sie atomar.
        rules = Path(__file__).with_name("dmduo.nft").read_text()
        write("dmduo.nft", "destroy table inet dmduo\n" + rules.replace('"dmduo"', '"wg0"'))
        hooks = "PreUp = nft -f /etc/nftables.d/dmduo.nft"
    else:
        hooks = ("PreUp = nft -f /etc/wireguard/dmduo.nft\n"
                 "PostDown = nft delete table inet dmduo")
    write("wg0.conf" if wg0 else "dmduo.conf", f"""[Interface]
Address = 10.77.42.1/32
ListenPort = 51820
PrivateKey = {server[0]}
{hooks}

[Peer]
PublicKey = {host[1]}
AllowedIPs = 10.77.42.2/32

[Peer]
PublicKey = {guest[1]}
AllowedIPs = 10.77.42.3/32
""")
    for name, local, remote, pair in [
        ("dmhost", 2, 3, host), ("dmgast", 3, 2, guest)
    ]:
        write(name + ".conf", f"""[Interface]
Address = 10.77.42.{local}/32
PrivateKey = {pair[0]}

[Peer]
PublicKey = {server[1]}
Endpoint = {endpoints[local]}
AllowedIPs = 10.77.42.{remote}/32
PersistentKeepalive = 25
""")


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("server", type=ipaddress.ip_address, help="Server-IP für den Host und standardmäßig auch den Gast")
    parser.add_argument("directory", type=Path)
    parser.add_argument("--gast-server", type=ipaddress.ip_address,
                        help="Andere IP desselben Servers für den Gast")
    parser.add_argument("--ipv4-port", type=int, default=51820,
                        help="Öffentlicher IPv4-Port bei Weiterleitung auf UDP 51820")
    parser.add_argument("--wg0", action="store_true",
                        help="wg0.conf und dauerhafte Filterdatei für /etc/nftables.d erzeugen")
    args = parser.parse_args()
    generate(args.directory, args.server, args.gast_server, args.ipv4_port, args.wg0)
