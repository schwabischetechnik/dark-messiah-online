"""Echter Relaytest mit zwei temporären Linux-Netzen und synthetischer SAV."""
from contextlib import ExitStack
import argparse
import configparser
import ipaddress
import os
from pathlib import Path
import select
import shutil
import socket
import subprocess as sp
import sys
import tempfile
import threading
import time

TOOLS = Path(__file__).resolve().parents[1] / "werkzeuge"
PROFILES = TOOLS.parent / "privat/zugang"


def endpoint(role, stack):
    cfg = configparser.ConfigParser(interpolation=None)
    cfg.read(PROFILES / f"{role}.conf")
    address, port = cfg["Peer"]["Endpoint"].rsplit(":", 1)
    ip = ipaddress.ip_address(address.strip("[]"))
    remote = stack.enter_context(socket.socket(
        socket.AF_INET6 if ip.version == 6 else socket.AF_INET, socket.SOCK_DGRAM))
    remote.connect((str(ip), int(port)))
    print(role, "über IPv" + str(ip.version), "Port", port, flush=True)
    return remote


def bridge(remote, local, port):
    # Nur verschlüsselte WireGuard-Datagramme zwischen zwei festen Sockets.
    while True:
        ready, _, _ = select.select([remote, local], [], [])
        for source in ready:
            try:
                if source is remote:
                    local.sendto(remote.recv(65535), ("127.0.0.1", port))
                else:
                    data, peer = local.recvfrom(65535)
                    if peer == ("127.0.0.1", port):
                        remote.send(data)
            except ConnectionRefusedError:
                pass


def tunnel(role, fd, steam=False):
    expected = {"lo", "tap0"} if steam else {"lo"}
    if {name for _, name in socket.if_nameindex()} != expected:
        raise RuntimeError("Kein leeres Testnetz")
    sp.run(["ip", "link", "set", "lo", "up"], check=True)
    remote = socket.socket(fileno=fd)
    local = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    local.bind(("127.0.0.1", 0))
    cfg = configparser.ConfigParser(interpolation=None)
    cfg.read(PROFILES / f"{role}.conf")
    own = cfg["Interface"]
    peer = cfg["Peer"]
    port = 41000
    sp.run(["ip", "link", "add", role, "type", "wireguard"], check=True)
    config = (f"[Interface]\nPrivateKey = {own['PrivateKey']}\nListenPort = {port}\n"
              f"[Peer]\nPublicKey = {peer['PublicKey']}\nAllowedIPs = {peer['AllowedIPs']}\n"
              f"Endpoint = 127.0.0.1:{local.getsockname()[1]}\nPersistentKeepalive = 25\n")
    sp.run(["wg", "setconf", role, "/dev/stdin"], input=config, text=True, check=True,
           stderr=sp.DEVNULL)
    threading.Thread(target=bridge, args=(remote, local, port), daemon=True).start()
    sp.run(["ip", "addr", "add", own["Address"], "dev", role], check=True)
    sp.run(["ip", "link", "set", role, "mtu", "1380", "up"], check=True)
    sp.run(["ip", "route", "add", peer["AllowedIPs"], "dev", role], check=True)
    for _ in range(60):
        handshake = sp.check_output(["wg", "show", role, "latest-handshakes"]).split()
        if len(handshake) == 2 and int(handshake[1]):
            print(role, "Handshake OK", flush=True)
            return
        time.sleep(.25)
    raise RuntimeError(f"{role}: kein Handshake")


def echo(sock):
    while True:
        data, peer = sock.recvfrom(2048)
        sock.sendto(data, peer)


def worker(role, fd, tmp, mode):
    tunnel(role, fd)
    pair = tmp / "privat/duosync"
    if role == "dmhost":
        for port in (27015, 27016):
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.bind(("10.77.42.2", port))
            threading.Thread(target=echo, args=(sock,), daemon=True).start()
        (tmp / "bereit").touch()
        sp.run([sys.executable, "-B", tmp / "werkzeuge/duosync.py", "host", "--einmal"],
               check=True, timeout=600 if mode == "mit-gast" else 50)
    else:
        sys.path.insert(0, str(pair / "gast"))
        import gastnetz
        (tmp / "empfangen").write_bytes(gastnetz.test(pair / "gast"))


def stop(proc):
    if proc.poll() is None:
        proc.terminate()
    proc.wait(timeout=5)


def run(mode):
    sys.path.insert(0, str(TOOLS))
    import duosync
    from test_launcher import sample
    with ExitStack() as stack:
        tmp = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        saves = tmp / "privat/duo/mm/SAVE"
        saves.mkdir(parents=True)
        (tmp / "werkzeuge").mkdir()
        for module in ("duosync.py", "spielstand.py"):
            shutil.copyfile(TOOLS / module, tmp / "werkzeuge" / module)
        pair = tmp / "privat/duosync"
        if mode == "test":
            duosync.setup(pair)
        else:
            for role in (("host",) if mode == "mit-gast" else ("host", "gast")):
                folder = pair / role
                folder.mkdir(parents=True)
                for name in ("privat.key", "partner.pem", "eigen.pem"):
                    shutil.copyfile(duosync.PAIR / role / name, folder / name)
            if mode == "paket":
                for name in ("duosync.py", "spielstand.py", "gastnetz.py"):
                    shutil.copyfile(duosync.PAIR / "gast" / name, pair / "gast" / name)
        data = sample([1, 2])
        name = f"{time.time_ns()}_{duosync.digest(data)}.sav"
        duosync.store(pair / "host/staende", name, data)
        procs = []
        for role in ("dmhost", "dmgast"):
            if role == "dmgast" and mode == "mit-gast":
                print("Gast kann jetzt netztest.cmd starten. Zeitfenster 10 Minuten.", flush=True)
                break
            remote = endpoint(role, stack)
            proc = sp.Popen(["unshare", "--user", "--map-root-user", "--net",
                             sys.executable, "-B", __file__, role, str(remote.fileno()), tmp, mode],
                            pass_fds=(remote.fileno(),))
            stack.callback(stop, proc)
            procs.append(proc)
            if role == "dmhost":
                for _ in range(90):
                    if proc.poll() is not None:
                        raise RuntimeError("Host vorzeitig beendet")
                    if (tmp / "bereit").exists():
                        break
                    time.sleep(.25)
                else:
                    raise RuntimeError("Host nicht bereit")
        for proc in reversed(procs):
            if proc.wait(timeout=620 if mode == "mit-gast" else 50):
                raise RuntimeError("Relaytest fehlgeschlagen")
        if mode == "mit-gast":
            print("Gast hat die Prüfsumme der Testdatei bestätigt.")
            return
        if (tmp / "empfangen").read_bytes() != data:
            raise RuntimeError("Archiv abweichend")
        print("TLS 27017: Gastkopie bytegleich")


if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[1] in ("dmhost", "dmgast"):
        worker(sys.argv[1], int(sys.argv[2]), Path(sys.argv[3]), sys.argv[4])
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("modus", choices=("test", "paket", "mit-gast"), nargs="?", default="test")
        run(parser.parse_args().modus)
