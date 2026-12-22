"""L15: Steam mit leerem Benutzerprofil und flüchtiger Duo-Bibliothek."""
import argparse
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import signal
import subprocess as sp
import sys
import tempfile
import time

import launcher
from spielstand import GAME, require

HOME = Path.home()
STEAM = launcher.STEAM
APPS = STEAM / "steamapps"
SLIRP = launcher.PRIVATE / "steamwerkzeuge/usr/bin/slirp4netns"
SLIRP_HASH = "c51b2fda8e64140d8856060e1e845542d99994882136fe7ef21a64325a486dda"
# Nur Programmdateien. Keine Konfiguration, Webdaten, Sitzung oder Bibliotheksliste.
CLIENT = """bin bootstrap.tar.xz clientui controller_base deb-installer friends graphics
legacycompat linux32 linux64 package public resource steam steam.sh steam_msg.sh steamrt32
steamrt64 steamui tenfoot ubuntu12_32 ubuntu12_64 GameOverlayRenderer64.dll steamclient.dll
steamclient64.dll steam_subscriber_agreement.txt fossilize_engine_filters.json""".split()
APPS_BY_ID = {2100: GAME.name, 1493710: "Proton - Experimental",
              4183110: "SteamLinuxRuntime_4", 228980: "Steamworks Shared"}


def manifest(text, app, name):
    for key, value in (("appid", str(app)), ("installdir", name), ("StateFlags", "4")):
        require(re.findall(rf'^\s*"{key}"\s+"([^"]*)"', text, re.M | re.I) == [value],
                f"Unbekannter Installationsstand für {app}")
    return re.sub(r'^\s*"LastOwner"\s+"[^"]*"', '', text, flags=re.M)


def check_source():
    launcher.safe_storage()
    require(launcher.COPY.resolve(strict=True) == launcher.COPY, "Verlinkte Testkopie")
    require(not any(p.is_symlink() for p in launcher.COPY.rglob("*")), "Link in Testkopie")
    require(launcher.inspect_game(launcher.COPY, True)["bereit"], "Testkopie nicht bereit")
    require(not (launcher.COPY / "mm.exe").samefile(GAME / "mm.exe"), "Originaldatei")
    for app, name in APPS_BY_ID.items():
        manifest((APPS / f"appmanifest_{app}.acf").read_text(), app, name)


def prepare(home):
    dest = home / STEAM.relative_to(HOME)
    common = dest / "steamapps/common"
    common.mkdir(parents=True)
    for name in CLIENT:
        item = STEAM / name
        require(not item.is_symlink(), "Verlinkter Clientbestandteil")
        if item.is_dir():
            shutil.copytree(item, dest / name, symlinks=True)
        else:
            shutil.copy2(item, dest / name)
    for app, name in APPS_BY_ID.items():
        file = f"appmanifest_{app}.acf"
        (dest / "steamapps" / file).write_text(manifest((APPS / file).read_text(), app, name))
        if app == 2100:
            (common / name).mkdir()
        else:
            source = APPS / "common" / name
            require(not source.is_symlink(), "Verlinkte Laufzeit")
            shutil.copytree(source, common / name, symlinks=True)
    return dest


def identity(path):
    stat = path.stat()
    return [stat.st_dev, stat.st_ino]


def inside():
    proof = json.loads(Path("/run/probe.json").read_text())
    require(identity(HOME) == proof["home"], "Falsches Home")
    for ns in ("net", "pid", "ipc"):
        require(os.readlink(f"/proc/self/ns/{ns}") != proof[ns], "Namensraum geteilt")
    for path in (Path(proof["private"]), HOME / ".steam/steam.pipe", STEAM / "config",
                 STEAM / "userdata", APPS / "compatdata", APPS / "shadercache",
                 APPS / "libraryfolders.vdf", Path("/tmp/steam")):
        require(not os.path.lexists(path), f"Unerwarteter Bestand {path.name}")
    require(GAME.is_mount() and identity(GAME / "mm.exe") != proof["exe"], "Original sichtbar")
    require(launcher.inspect_game(GAME, True)["fehler"] == ["Proton-Profil fehlt"],
            "Startdateien oder Mods abweichend")
    require(not any((GAME / "mm/SAVE").iterdir()), "Spielstände sichtbar")
    require({p.name for p in APPS.glob("appmanifest*")} ==
            {f"appmanifest_{app}.acf" for app in APPS_BY_ID}, "Fremde Bibliothek")
    for folder in (GAME, GAME / "mm/SAVE", STEAM):
        with tempfile.NamedTemporaryFile(dir=folder) as test:
            test.write(b"probe")
    print("Getrenntes Home, Netz, IPC und Prozesse. Duo-Engine geprüft, SAVE und Profil leer.", flush=True)


def inside_probe():
    inside()
    import socket
    from test_launcher import sample

    route = sp.check_output(["ip", "route", "get", "10.77.42.3"], text=True)
    default = sp.check_output(["ip", "-4", "route", "show", "default"], text=True)
    require("dev dmhost" in route and "dev tap0" in default, "Falsche Netzwege")
    folder = GAME / "mm/SAVE"
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.bind(("10.77.42.2", 27015))
        sock.settimeout(35)
        (folder / "probe.sav").write_bytes(sample([1, 2]))
        data, peer = sock.recvfrom(2048)
        sock.sendto(data, peer)
        for _ in range(350):
            if (folder / "empfang-ok").exists():
                return
            time.sleep(.1)
        raise ValueError("Gastbestätigung fehlt")


def sandbox(home, proof, saves=None):
    cmd = ["bwrap", "--new-session", "--die-with-parent", "--unshare-all", "--clearenv",
           "--ro-bind", "/usr", "/usr", "--ro-bind", "/etc", "/etc",
           "--ro-bind", "/sys", "/sys", "--proc", "/proc", "--dev", "/dev",
           "--tmpfs", "/tmp", "--tmpfs", "/run", "--dir", "/var/tmp",
           "--symlink", "/run", "/var/run", "--dir", f"/run/user/{os.getuid()}",
           "--bind", home, HOME, "--overlay-src", launcher.COPY, "--tmp-overlay", GAME,
           "--ro-bind", proof, "/run/probe.json",
           "--ro-bind", launcher.ROOT / "werkzeuge", "/opt/probe", "--chdir", HOME]
    if saves is None:
        cmd += ["--tmpfs", GAME / "mm/SAVE"]
    else:
        require(saves.resolve(strict=True) == saves and not any(saves.iterdir()),
                "Neuer leerer Partieordner erforderlich")
        cmd += ["--bind", saves, GAME / "mm/SAVE"]
    for name in ("bin", "sbin", "lib", "lib64"):
        cmd += ["--symlink", "usr/" + name, "/" + name]
    for key, val in dict(HOME=HOME, USER=os.environ["USER"], LANG="C.UTF-8",
                         PATH="/usr/bin:/bin:/usr/games", XDG_RUNTIME_DIR=f"/run/user/{os.getuid()}").items():
        cmd += ["--setenv", key, val]
    return cmd


def run(root, mode):
    home = root / "home"
    home.mkdir(mode=0o700)
    prepare(home)
    proof = root / "probe.json"
    proof.write_text(json.dumps(dict(private=str(launcher.PRIVATE), home=identity(home), exe=identity(GAME / "mm.exe"),
                                   **{n: os.readlink("/proc/self/ns/" + n) for n in ("net", "pid", "ipc")})))
    saves = None
    if mode == "duo":
        saves = Path(tempfile.mkdtemp(prefix="partie.", dir=launcher.PRIVATE))
        print("Dauerhafter SAVE-Ordner", saves, flush=True)
    elif mode == "netzprobe":
        saves = root / "probe-saves"
        saves.mkdir()
    cmd = sandbox(home, proof, saves)
    check = ["python3", "-B", "/opt/probe/steamclient.py", "intern"]
    sp.run(cmd + check, check=True)
    if mode != "pruefen":
        client(root, cmd, saves, mode == "netzprobe")


def stop(proc):
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except sp.TimeoutExpired:
            proc.kill()
            proc.wait()


def client(root, cmd, saves, probe):
    slirp = shutil.which("slirp4netns")
    if not slirp:
        require(hashlib.sha256(SLIRP.read_bytes()).hexdigest() == SLIRP_HASH,
                "Unbekanntes slirp4netns")
        slirp = SLIRP
    number = next(i for i in range(120, 200) if not Path(f"/tmp/.X11-unix/X{i}").exists()
                  and not Path(f"/tmp/.X{i}-lock").exists())
    display = f":{number}"
    sock = Path(f"/tmp/.X11-unix/X{number}")
    auth = root / "auth"
    auth.touch()
    sp.run(["xauth", "-f", auth, "source", "-"], text=True, check=True,
           input=f"add {display} MIT-MAGIC-COOKIE-1 {secrets.token_hex(16)}\n")
    dns = root / "resolv.conf"
    dns.write_text("nameserver 10.0.2.3\n")
    logdir = Path(tempfile.mkdtemp(prefix="steamlog.", dir=launcher.PRIVATE))
    print("Privates Protokoll", logdir, flush=True)
    with ExitStack() as stack:
        log = stack.enter_context((logdir / "start.log").open("xb"))

        def spawn(args, pass_fds=()):
            proc = sp.Popen(args, stdin=sp.DEVNULL, stdout=log, stderr=log, pass_fds=pass_fds)
            stack.callback(stop, proc)
            return proc

        if not probe:
            xephyr = spawn(["Xephyr", display, "-screen", "1440x900", "-nolisten", "tcp",
                            "-auth", auth, "-noreset", "-title", "Dark Messiah Online | Steam-Test"])
            for _ in range(100):
                require(xephyr.poll() is None, "Xephyr beendet")
                if sock.is_socket() and sp.run(["xdpyinfo", "-display", display], stdout=sp.DEVNULL,
                        stderr=sp.DEVNULL, env={"XAUTHORITY": str(auth)}).returncode == 0:
                    break
                time.sleep(.1)
            else:
                raise ValueError("Keine eigene Anzeige")
            cmd += ["--ro-bind", sock, sock, "--ro-bind", auth, "/run/xauth",
                    "--setenv", "DISPLAY", display, "--setenv", "XAUTHORITY", "/run/xauth",
                    "--ro-bind", dns, "/etc/resolv.conf"]
            if Path("/dev/dri/renderD128").exists():
                cmd += ["--dev-bind", "/dev/dri/renderD128", "/dev/dri/renderD128"]
        # Das Netz zuerst anlegen. Bubblewrap erzeugt intern weitere
        # Benutzernamensräume, in denen slirp das Netz nicht einrichten kann.
        cmd.insert(cmd.index("--unshare-all") + 1, "--share-net")
        cmd += ["bash", "-ec", """
            python3 -B /opt/probe/steamclient.py intern
            ip -4 route show default | grep -q 'dev tap0'
            xdpyinfo >/dev/null
            exec dbus-run-session -- bash -ec '
                metacity --sm-disable --no-composite &
                wm=$!
                for i in {1..100}; do
                    kill -0 "$wm"
                    if xprop -root _NET_SUPPORTING_WM_CHECK | grep -q "window id"; then
                        echo "Fenstermanager bereit"
                        exec /usr/games/steam -cef-disable-gpu
                    fi
                    sleep .1
                done
                exit 1
            '
        """]
        outer = ["unshare", "--map-current-user", "--net", "bash", "-ec",
                 'for i in {1..200}; do if ip -4 route show default | grep -q "dev tap0"; '
                 'then exec "$@"; fi; sleep .1; done; exit 1', "steam-net"]
        fds = ()
        if saves is not None:
            import duosync
            server = launcher.ROOT / "server"
            sys.path.insert(0, str(server))
            import relaytest
            pair = duosync.PAIR
            if probe:
                pair = root / "privat/duosync"
                duosync.setup(pair)
                cmd[-1] = "exec python3 -B /opt/probe/steamclient.py intern-netz"
            duosync.context(pair / "host", True)
            remote = relaytest.endpoint("dmhost", stack)
            fds = (remote.fileno(),)
            outer.insert(1, "--keep-caps")
            outer += [sys.executable, "-B", server / "spielnetz.py", str(remote.fileno()),
                      saves, pair / "host", os.readlink("/proc/self/ns/net")]
        steam = spawn(outer + cmd, fds)
        ns = f"/proc/{steam.pid}/ns"
        for _ in range(100):
            require(steam.poll() is None, "Testumgebung beendet")
            if os.readlink(ns + "/net") != os.readlink("/proc/self/ns/net"):
                break
            time.sleep(.05)
        else:
            raise ValueError("Kein eigenes Netz")
        net = spawn([slirp, "--configure", "--disable-host-loopback",
                     "--userns-path=" + ns + "/user", str(steam.pid), "tap0"])
        if probe:
            for _ in range(150):
                require(steam.poll() is None, "Netzprobe vorzeitig beendet")
                if list((pair / "host/staende").glob("*.sav")):
                    break
                time.sleep(.2)
            else:
                raise ValueError("Testdatei aus Spielumgebung fehlt")
            guest = relaytest.endpoint("dmgast", stack)
            sp.run(["unshare", "--map-root-user", "--net", sys.executable, "-B",
                    relaytest.__file__, "dmgast", str(guest.fileno()), root, "probe"],
                   pass_fds=(guest.fileno(),), timeout=30, check=True)
            require((root / "empfangen").read_bytes() == (saves / "probe.sav").read_bytes(),
                    "Übertragene SAV abweichend")
            (saves / "empfang-ok").touch()
            print("Isolierte Spielumgebung: UDP und SAV über Relay bestätigt")
        while steam.poll() is None:
            require(probe or xephyr.poll() is None, "Fenster geschlossen")
            require(net.poll() is None, "Testnetz beendet")
            time.sleep(.5)
        require(steam.returncode == 0, "Steam beendet mit Fehler")


def status():
    # Nur die eigene Testsitzung anhand ihres Home-Inodes identifizieren.
    sessions = []
    for folder in launcher.PRIVATE.glob("steamtest.*"):
        if folder.is_symlink() or not (folder / "probe.json").is_file():
            continue
        proof = json.loads((folder / "probe.json").read_text())
        if identity(folder / "home") == proof["home"]:
            sessions.append(proof)
    require(sessions, "Keine vorbereitete Sitzung")
    for proc in Path("/proc").glob("[0-9]*"):
        try:
            if (proc / "comm").read_text().strip() != "steam":
                continue
            root = proc / "root"
            home = root / HOME.relative_to("/")
            proof = next((p for p in sessions if identity(home) == p["home"]), None)
            if proof is None:
                continue
            require(all(os.readlink(proc / "ns" / ns) != proof[ns]
                        for ns in ("net", "ipc", "pid")), "Sitzung nicht getrennt")
            game = root / GAME.relative_to("/")
            require(identity(game / "mm.exe") != proof["exe"], "Original sichtbar")
            for name, digest in {**launcher.HASHES, "bin/engine.dll": launcher.DUO_HASH}.items():
                require(hashlib.sha256((game / name).read_bytes()).hexdigest() == digest,
                        "Geänderte Testdatei: " + name)
            apps = root / APPS.relative_to("/")
            manifest((apps / "appmanifest_2100.acf").read_text(), 2100, GAME.name)
            print("Isolierter Steam-Client mit geprüfter Duo-Engine und Mod-Dateien.")
            print("Proton-Profil vorhanden:", (apps / "compatdata/2100/pfx").is_dir())
            return
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue
    raise ValueError("Keine laufende Testsitzung mit sichtbarer Testkopie nachweisbar")


def terminate(signum, frame):
    # Auch bei regulärem Sitzungsabbruch ExitStack und TemporaryDirectory verlassen.
    raise SystemExit(128 + signum)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("modus", choices=("pruefen", "start", "desktop", "status", "intern", "intern-netz", "duo", "partie", "netzprobe"))
    mode = parser.parse_args().modus
    if mode in ("desktop", "partie"):
        # Der Desktop besitzt die interaktive Sitzung auch nach Ende des Aufrufers.
        sp.run(["gnome-terminal", "--title=Dark Messiah Online | Testprotokoll",
                "--", "/usr/bin/python3", "-B", str(Path(__file__).resolve()), "duo" if mode == "partie" else "start"], check=True)
        return
    if mode == "status":
        return status()
    if mode == "intern-netz":
        return inside_probe()
    if mode == "intern":
        return inside()
    signal.signal(signal.SIGTERM, terminate)
    signal.signal(signal.SIGHUP, terminate)
    os.umask(0o077)
    check_source()
    with tempfile.TemporaryDirectory(prefix="steamtest.", dir=launcher.PRIVATE) as tmp:
        run(Path(tmp), mode)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, sp.CalledProcessError) as error:
        sys.exit(f"Steam-Test gestoppt: {error}")
