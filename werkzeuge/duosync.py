"""Versionierte Duo-Sicherungen über den privaten Tunnel. Keine Schreibzugriffe ins Spiel."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import os
from pathlib import Path
import re
import shutil
import socket
import ssl
import struct
import subprocess
import sys
import tempfile
import time

from spielstand import players, require

HOST, GUEST, PORT = "10.77.42.2", "10.77.42.3", 27017
LIMIT = 64 * 1024 * 1024
NAME = re.compile(r"[0-9]{19}_[0-9a-f]{64}\.sav")
PRIVATE = Path(__file__).resolve().parents[1] / "privat"
PAIR = PRIVATE / "duosync"
ERRORS = (OSError, ValueError, struct.error, KeyError)


def setup(root):
    root.mkdir(mode=0o700, parents=True, exist_ok=False)
    for role, usage in (("host", "serverAuth"), ("gast", "clientAuth")):
        folder = root / role
        folder.mkdir(mode=0o700)
        subprocess.run(["openssl", "req", "-x509", "-newkey", "ec",
                        "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes", "-days", "365",
                        "-subj", f"/CN=duo-{role}", "-addext", f"subjectAltName=DNS:duo-{role}",
                        "-addext", "basicConstraints=critical,CA:FALSE",
                        "-addext", f"extendedKeyUsage={usage}",
                        "-keyout", folder / "privat.key", "-out", folder / "eigen.pem"], check=True)
    for role, peer in (("host", "gast"), ("gast", "host")):
        shutil.copyfile(root / peer / "eigen.pem", root / role / "partner.pem")
    for module in ("duosync.py", "spielstand.py", "gastnetz.py"):
        shutil.copyfile(Path(__file__).with_name(module), root / "gast" / module)
    (root / "gast/netztest.cmd").write_bytes(
        b'@echo off\r\npy -3 -B "%~dp0gastnetz.py"\r\npause\r\n')
    (root / "gast/start.cmd").write_bytes(
        b'@echo off\r\npy -3 -B "%~dp0duosync.py" gast\r\npause\r\n')


def context(folder, host):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER if host else ssl.PROTOCOL_TLS_CLIENT)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_3
    ctx.load_cert_chain(folder / "eigen.pem", folder / "privat.key")
    ctx.load_verify_locations(cafile=str(folder / "partner.pem"))
    ctx.verify_mode = ssl.CERT_REQUIRED
    return ctx


def regular(path):
    require(not path.is_symlink() and path.is_file(), "Keine reguläre Datei")
    info = path.stat()
    require(0 < info.st_size <= LIMIT, "SAV außerhalb des Größenlimits")
    return info.st_ino, info.st_mtime_ns, info.st_size, info.st_ctime_ns


def read_save(path):
    before = regular(path)
    with path.open("rb") as stream:
        data = stream.read(LIMIT + 1)
    require(before == regular(path) and before[2] == len(data), "SAV wird geschrieben")
    return data


def digest(data):
    require(0 < len(data) <= LIMIT, "Ungültige Größe")
    _, rows = players(data)
    require([row[0] for row in rows] == [1, 2], "Keine zwei Spielerplätze")
    return hashlib.sha256(data).hexdigest()


def store(folder, name, data):
    require(NAME.fullmatch(name) and digest(data) == name[20:-4], "Ungültige Version oder Prüfsumme")
    require(not folder.is_symlink(), "Verlinktes Archiv")
    folder.mkdir(mode=0o700, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        stage = Path(temp) / "stand"
        stage.write_bytes(data)
        require(read_save(stage) == data, "Fehler beim Schreiben")
        os.link(stage, folder / name)  # Kein Überschreiben, auch bei parallelem Empfang.


def versions(folder):
    require(not folder.is_symlink(), "Verlinktes Archiv")
    return sorted(p.name for p in folder.iterdir() if NAME.fullmatch(p.name))


class Watch:
    """Nur nach dem Start neu angelegte oder geänderte SAVs beobachten."""
    def __init__(self, saves, archive):
        self.saves, self.archive = saves, archive
        require(saves.resolve(strict=True) == saves.absolute(), "Umgeleiteter SAVE-Ordner")
        require(not archive.is_symlink(), "Verlinktes Archiv")
        archive.mkdir(mode=0o700, exist_ok=True)
        self.known = self.scan()
        self.pending = {}
        self.hashes = {name[20:-4] for name in versions(archive)}

    def scan(self):
        found = {}
        for path in self.saves.iterdir():
            if path.suffix.lower() == ".sav":
                try:
                    stamp = regular(path)
                    # Gleiche Größe und Zeitstempel schließen ein Überschreiben nicht aus.
                    with path.open("rb") as stream:
                        sha = hashlib.file_digest(stream, "sha256").hexdigest()
                    if stamp == regular(path):
                        found[path] = stamp, sha
                except ERRORS:
                    continue
        return found

    def poll(self):
        current = self.scan()
        for path, stamp in current.items():
            if self.known.get(path) == stamp:
                self.pending.pop(path, None)
                continue
            try:
                if self.pending.get(path) != stamp:
                    self.pending[path] = stamp
                    continue
                self.pending.pop(path)
                sha = stamp[1]
                data = read_save(path)
                if hashlib.sha256(data).hexdigest() != sha:
                    continue
                self.known[path] = stamp
                if sha not in self.hashes:
                    name = f"{time.time_ns():019d}_{sha}.sav"
                    store(self.archive, name, data)
                    self.hashes.add(sha)
                    print("Host gesichert", name, flush=True)
            except (ValueError, KeyError, struct.error) as error:
                print("SAV übersprungen", path.name, error, file=sys.stderr)
            except OSError:
                self.known.pop(path, None)
                raise
        for items in (self.pending, self.known):
            for path in items.keys() - current.keys():
                del items[path]


def exact(sock, size):
    data = bytearray()
    while len(data) < size:
        block = sock.recv(min(size - len(data), 65536))
        require(block, "Übertragung abgebrochen")
        data.extend(block)
    return bytes(data)


def offer(sock, folder):
    for name in versions(folder):
        sock.sendall(b"V" + name.encode("ascii"))
        reply = exact(sock, 1)
        if reply == b"H":
            continue
        require(reply == b"G", "Ungültige Anforderung")
        data = read_save(folder / name)
        require(digest(data) == name[20:-4], "Hostarchiv beschädigt")
        sock.sendall(struct.pack("!I", len(data)))
        sock.sendall(data)
        require(exact(sock, 64) == name[20:-4].encode(), "Bestätigung fehlt")
        print("Gast bestätigt", name, flush=True)
    sock.sendall(b"E")


def receive(sock, folder, cache):
    require(not folder.is_symlink(), "Verlinktes Archiv")
    folder.mkdir(mode=0o700, exist_ok=True)
    known = {name[:19]: name for name in versions(folder)}
    while True:
        marker = exact(sock, 1)
        if marker == b"E":
            return
        require(marker == b"V", "Unbekanntes Protokoll")
        name = exact(sock, 88).decode("ascii")
        require(NAME.fullmatch(name), "Ungültiger Versionsname")
        require(known.setdefault(name[:19], name) == name, "Versionskonflikt")
        target = folder / name
        if target.exists() or target.is_symlink():
            stamp = regular(target)
            if cache.get(name) != stamp:
                require(digest(read_save(target)) == name[20:-4], "Gastarchiv beschädigt")
                cache[name] = stamp
            sock.sendall(b"H")
            continue
        sock.sendall(b"G")
        size, = struct.unpack("!I", exact(sock, 4))
        require(0 < size <= LIMIT, "Ungültige Übertragungsgröße")
        store(folder, name, exact(sock, size))
        cache[name] = regular(target)
        sock.sendall(name[20:-4].encode())
        print("Gast gesichert", name, flush=True)


def serve(folder, saves, once, ready=None):
    ctx = context(folder, True)
    watch = Watch(saves, folder / "staende")
    def exchange(conn, peer):
        with conn:
            require(peer[0] == GUEST, "Unbekannter Gast")
            conn.settimeout(30)
            with ctx.wrap_socket(conn, server_side=True) as secure:
                offer(secure, watch.archive)

    # Auch während einer längeren Übertragung weiter auf neue SAVs achten.
    with socket.socket() as listener, ThreadPoolExecutor(max_workers=1) as pool:
        listener.bind((HOST, PORT))
        listener.listen(2)
        if ready is not None:
            ready.set()
        print("Host bereit", flush=True)
        active = None
        while True:
            watch.poll()
            if active is not None:
                if not active.done():
                    time.sleep(1)
                    continue
                try:
                    active.result()
                except ERRORS as error:
                    if once:
                        raise
                    print("Abgleich abgebrochen", error, file=sys.stderr)
                if once:
                    return
                active = None
            listener.settimeout(1)
            try:
                conn, peer = listener.accept()
            except TimeoutError:
                continue
            active = pool.submit(exchange, conn, peer)
            time.sleep(1)


def pull(folder, once):
    ctx = context(folder, False)
    cache = {}
    while True:
        try:
            with socket.create_connection((HOST, PORT), timeout=30, source_address=(GUEST, 0)) as conn:
                with ctx.wrap_socket(conn, server_hostname="duo-host") as secure:
                    receive(secure, folder / "staende", cache)
            if once:
                return
        except ERRORS as error:
            if once:
                raise
            print("Abgleich ausstehend", error, file=sys.stderr)
        time.sleep(5)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rolle", choices=["einrichten", "host", "gast"])
    parser.add_argument("--einmal", action="store_true")
    args = parser.parse_args()
    if args.rolle == "einrichten":
        setup(PAIR)
        print("Privates Gastpaket", PAIR / "gast")
    elif args.rolle == "host":
        serve(PAIR / "host", PRIVATE / "duo/mm/SAVE", args.einmal)
    else:
        pull(Path(__file__).resolve().parent, args.einmal)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except (*ERRORS, subprocess.CalledProcessError) as error:
        sys.exit(f"Abgleich angehalten: {error}")
