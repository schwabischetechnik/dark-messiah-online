"""Verbindet ausschließlich den privaten Steam-Netzbereich mit dem Duo-Relay."""
import os
from pathlib import Path
import subprocess as sp
import sys
import threading
import time

import relaytest

sys.path.insert(0, str(relaytest.TOOLS))
import duosync


def main():
    fd, saves, pair, original_net, *cmd = sys.argv[1:]
    if not cmd or cmd[0] != "bwrap" or "--share-net" not in cmd:
        raise ValueError("Isolierter Startbefehl fehlt")
    if os.readlink("/proc/self/ns/net") == original_net:
        raise ValueError("Kein eigenes Netz")
    relaytest.tunnel("dmhost", int(fd), steam=True)
    ready = threading.Event()
    sync = threading.Thread(target=duosync.serve, args=(Path(pair), Path(saves), False, ready),
                            daemon=True)
    sync.start()
    if not ready.wait(5):
        raise RuntimeError("Speicherabgleich nicht bereit")
    # Keine Schlüssel oder offenen Netzwerkdeskriptoren an die Spielumgebung vererben.
    with sp.Popen(["setpriv", "--ambient-caps=-all", "--inh-caps=-all", *cmd], close_fds=True) as game:
        while game.poll() is None:
            if not sync.is_alive():
                print("Speicherabgleich ausgefallen. Bitte vor dem Beenden prüfen.", flush=True)
                break
            time.sleep(.5)
        return game.wait()


if __name__ == "__main__":
    sys.exit(main())
