"""Beobachter für die eigene Xvfb-Sitzung von spielstarttest.sh."""
import hashlib
import os
from pathlib import Path
import subprocess as sp
import time

from PIL import Image

ROOT = Path("/tmp/probe/privat")
REPORT = Path("/tmp/report")
TITLE = "Dark Messiah Mod Launcher"
# Geprüfte RGB-Ausschnitte der aktiven Mod-Zeilen und von Launch with Mods.
CHECKS = {
    "32a727bf934586af60936198d85ad3787ad20178fe25a6f0782e2600804c2754",
    "ac1233dbf1fffa846b68d28aba077f421749a59474c072d7a96adf70aa43bcf3",
}


def x(*args):
    return sp.check_output(["xdotool", *args], text=True).strip()


def windows():
    result = sp.run(["xdotool", "search", "--onlyvisible", "--name", "."],
                    stdout=sp.PIPE, text=True)
    return {w: x("getwindowname", w) for w in result.stdout.split()}


def capture(window, name):
    path = REPORT / (name + ".png")
    sp.run(["import", "-window", window, path], check=True)
    with Image.open(path) as image:
        return image.convert("RGB")


def matches(image):
    pixels = image.crop((50, 118, 200, 178)).tobytes() + image.crop((320, 399, 480, 422)).tobytes()
    return image.size == (800, 600) and hashlib.sha256(pixels).hexdigest() in CHECKS


def processes():
    found = set()
    for proc in Path("/proc").glob("[0-9]*"):
        try:
            if (proc / "comm").read_text().strip().lower() != "mm.exe":
                continue
            cwd = (proc / "cwd").readlink()
            prefix = next((v for v in (proc / "environ").read_bytes().split(b"\0")
                           if v.startswith(b"WINEPREFIX=")), b"").decode()
            files = sorted({line.split(None, 5)[-1] for line in
                            (proc / "maps").read_text().splitlines()
                            if "/privat/duo/" in line})
            found.add((proc.name, str(cwd), prefix, tuple(files)))
        except (FileNotFoundError, ProcessLookupError):
            continue
    return found


def missing_interface(visible, image):
    return ("Error!" in visible.values() and image.size == (1920, 1080)
            and hashlib.sha256(image.crop((875, 525, 1087, 548)).tobytes()).hexdigest()
            in {"8c98a1015079c05dd0bccf14839f0dc2d5434bc90dac843a513bfb3f023a226c",
                "35b1589c5d10890743ed1d12b64bd5d72aabab5ba4290cab0d2ff5ca714f66ab"})


def check_paths(entries):
    for _, cwd, prefix, files in entries:
        if (cwd != str(ROOT / "duo") or prefix.rstrip("/") != f"WINEPREFIX={ROOT}/proton/pfx"
                or str(ROOT / "duo/mm.exe") not in files):
            raise SystemExit("Spielpfad oder Profil abweichend")


def variant_script(script, variant):
    """Ändert nur die temporäre Kopie. Bei geändertem Startbefehl abbrechen."""
    base = 'exec "$STEAM_COMPAT_CLIENT_INSTALL_PATH/steamapps/common/Proton - Experimental/proton" run "$PWD/mm.exe"'
    if script.count(base) != 1:
        raise SystemExit("Unbekannter Proton-Aufruf")
    command = base
    if variant in ("warten", "runtime", "runtime-steam"):
        command = command.replace(" run ", " waitforexitandrun ")
    if variant in ("runtime", "runtime-steam"):
        command = command.replace("exec ", "exec /tmp/steamrt4/_v2-entry-point --verb=waitforexitandrun -- ")
    if variant in ("steam", "runtime-steam"):
        command += " -steam"
    return script.replace(base, command)


def main():
    if Path.cwd() != ROOT.parent or not Path("privat/duo").is_mount():
        raise SystemExit("Nur innerhalb der Startprobe ausführen")
    if os.environ["VARIANTE"] == "kette":
        import steamweg
        proton = steamweg.launch_probe()
    else:
        script = Path("werkzeuge/duo-start.sh")
        script.write_text(variant_script(script.read_text(), os.environ["VARIANTE"]))
        proton = sp.Popen(["bash", "-x", "werkzeuge/duo-start.sh"], stdin=sp.DEVNULL)
    for _ in range(60):
        time.sleep(1)
        if proton.poll() is not None:
            raise SystemExit(f"Proton vor dem Mod-Fenster beendet ({proton.returncode})")
        visible = windows()
        if TITLE in visible.values():
            break
    else:
        raise SystemExit("Mod-Fenster fehlt")
    time.sleep(2)
    window, = [w for w, title in visible.items() if title == TITLE]
    before = processes()
    print("Vor dem Start", before)
    image = capture(window, "start")
    if os.environ["VARIANTE"] == "bild":
        return
    if len(before) != 1 or not matches(image):
        raise SystemExit("Prozess, Größe, Mods oder Schaltfläche abweichend")
    check_paths(before)
    if windows() != {window: TITLE}:
        raise SystemExit("Fenster nicht eindeutig sichtbar")
    x("mousemove", "--window", window, "400", "410")
    if f"WINDOW={window}" not in x("getmouselocation", "--shell").splitlines():
        raise SystemExit("Maus außerhalb des Fensters")
    x("click", "1")
    last = None
    for i in range(45):
        time.sleep(1)
        state = windows(), processes()
        if state != last:
            print(i, state)
            last = state
        check_paths(state[1])
        if i in (3, 10, 25, 44) or proton.poll() is not None:
            screen = capture("root", f"anzeige-{i}")
            if missing_interface(state[0], screen):
                raise SystemExit("SteamStartup() failed: Missing interface")
        if proton.poll() is not None:
            break
    raise SystemExit("Spielstart ungeprüft")


if __name__ == "__main__":
    main()
