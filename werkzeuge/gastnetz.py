"""Verbindung zum wartenden Testhost über WireGuard und TLS prüfen."""
import os
from pathlib import Path
import socket
import sys
import tempfile

import duosync


def test(folder):
    for port in (27015, 27016):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.bind((duosync.GUEST, 0))
            sock.connect((duosync.HOST, port))
            sock.settimeout(.75)
            data = os.urandom(1200)
            for _ in range(4):
                sock.send(data)
                try:
                    reply = sock.recv(2048)
                except socket.timeout:
                    continue
                if port != 27015 or reply != data:
                    raise ValueError("Unerwartete Antwort")
                print("UDP 27015: 1200 Bytes bestätigt", flush=True)
                break
            else:
                if port == 27015:
                    raise ValueError("Keine Antwort. Tunnel und wartenden Testhost prüfen.")
                print("UDP 27016: keine Antwort", flush=True)
    ctx = duosync.context(folder, False)
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "probe"
        with socket.create_connection((duosync.HOST, duosync.PORT), timeout=15,
                                      source_address=(duosync.GUEST, 0)) as conn:
            with ctx.wrap_socket(conn, server_hostname="duo-host") as secure:
                duosync.receive(secure, target, {})
        names = duosync.versions(target)
        if len(names) != 1:
            raise ValueError("Genau eine Testdatei erwartet")
        print("TCP 27017: TLS und Prüfsumme OK. Testdatei wird entfernt.")
        return (target / names[0]).read_bytes()


if __name__ == "__main__":
    try:
        test(Path(__file__).resolve().parent)
    except duosync.ERRORS as error:
        sys.exit(f"Netztest angehalten: {error}")
