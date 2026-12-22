"""Eng begrenzte Startprobe für App 2100. Kein Aufruf der Steam-Bibliothek."""
import hashlib
import os
import shutil
from pathlib import Path
import re
import shlex
import subprocess
import sys

import launcher
from spielstand import GAME, require

STEAM = launcher.STEAM
APPS = STEAM / "steamapps"
TOOLS = STEAM / "ubuntu12_32"
PROFILE = APPS / "compatdata/2100"
CACHE = APPS / "shadercache/2100"
PREFIX = [str(TOOLS / "steam-launch-wrapper"), "--", str(TOOLS / "reaper"),
          "SteamLaunch", "AppId=2100", "--"]
RUNTIME = [str(APPS / "common/SteamLinuxRuntime_4/_v2-entry-point"),
           "--verb=waitforexitandrun", "--"]
PROTON = [str(launcher.PROTON), "waitforexitandrun"]
GAME_ARGS = [str(GAME / "mm.exe"), "-steam"]
CHAIN = PREFIX + RUNTIME + PROTON + GAME_ARGS
ROOT = Path("/tmp/probe/privat")


def logged_chain(log):
    # Nur vergleichen. Keine Shell und keine Ausführung von Text aus dem Log.
    pattern = re.compile(r'\] AppID 2100 adding PID \d+ as a tracked process "(.*)"$')
    found = None
    for line in log:
        match = pattern.search(line.rstrip())
        if match:
            found = match[1]
    require(found is not None, "Kein Start für App 2100 im Steam-Protokoll")
    require(shlex.split(found) == CHAIN, "Letzter protokollierter Aufruf weicht ab")


def validate(args, env):
    require(args in (CHAIN, RUNTIME + PROTON + GAME_ARGS), "Unbekannte Startkette")
    require(env.get("SteamAppId") == "2100", "SteamAppId fehlt oder weicht ab")
    for key in ("SteamGameId", "STEAM_COMPAT_APP_ID"):
        require(env.get(key, "2100") == "2100", "Abweichende App-ID")
    for key, path in (("STEAM_COMPAT_DATA_PATH", PROFILE),
                      ("STEAM_COMPAT_INSTALL_PATH", GAME),
                      ("STEAM_COMPAT_CLIENT_INSTALL_PATH", STEAM),
                      ("STEAM_COMPAT_SHADER_PATH", CACHE)):
        require(env.get(key, str(path)) in (str(path), str(path) + "/"),
                f"Abweichender Quellpfad für {key}")


def plan():
    # Nur feste Argumente und neue Pfade in der leeren Bubblewrap-Umgebung.
    game = ROOT / "duo"
    command = PREFIX + ["/tmp/steamrt4/_v2-entry-point", *RUNTIME[1:],
                        *PROTON, str(game / "mm.exe"), "-steam"]
    paths = {"STEAM_COMPAT_INSTALL_PATH": str(game),
             "STEAM_COMPAT_DATA_PATH": str(ROOT / "proton"),
             "STEAM_COMPAT_SHADER_PATH": str(ROOT / "shadercache"),
             "STEAM_COMPAT_CLIENT_INSTALL_PATH": str(STEAM),
             "SteamAppId": "2100", "SteamGameId": "2100"}
    return command, game, paths


def launch_probe():
    command, game, paths = plan()
    require(launcher.PRIVATE == ROOT and game.is_mount(), "Testumgebung fehlt")
    for path in (GAME, PROFILE, CACHE):
        require(path.is_mount() and not any(path.iterdir()), "Original nicht verdeckt")
    for path in (game / "mm.exe", game / "bin/engine.dll", ROOT / "proton/pfx/drive_c"):
        require(path.resolve(strict=True) == path, "Umgeleiteter Zielpfad")
    launcher.safe_storage()
    report = launcher.inspect_game(game, True)
    require(report["bereit"], ", ".join(report["fehler"]))
    (ROOT / "shadercache").mkdir()
    print("Startprobe", command, game, paths)
    return subprocess.Popen(command, cwd=game, env={**os.environ, **paths, "PWD": str(game)},
                            stdin=subprocess.DEVNULL)


def probe_env():
    # Steam bringt einen eigenen PATH mit. Nur Systemprogramme und das
    # separat geprüfte Debian-Xvfb aus der Projektprobe zulassen.
    env = {"HOME": str(Path.home()), "PATH": "/usr/bin:/bin"}
    if not all(shutil.which(x, path=env["PATH"]) for x in ("Xvfb", "xvfb-run")):
        directory = Path(os.environ.get("DM_XBIN", ""))
        require(directory.is_absolute() and ":" not in str(directory), "DM_XBIN für Xvfb fehlt")
        for name, digest in (
            ("Xvfb", "16667b1eaafbe0b09527c2152e45f81b4b8e977012281062fc2fb2427afa66ce"),
            ("xvfb-run", "97e86a102eee7212bfa3bf87d452b27dd4f16ef6e68658eeae20bca63db2ceee"),
        ):
            require(hashlib.sha256((directory / name).read_bytes()).hexdigest() == digest,
                    f"Unbekannte Datei {name}")
        env["PATH"] += ":" + str(directory)
    return env


def main(args):
    if args in (["pruefen"], ["nachstellen"]):
        with (STEAM / "logs/gameprocess_log.txt").open(errors="replace") as log:
            logged_chain(log)
        if args == ["pruefen"]:
            print("Protokollierte Startkette für 2100 erkannt. Kein Start.")
            return 0
        validate(CHAIN, {"SteamAppId": "2100"})
    elif args and args[0] == "probe":
        validate(args[1:], os.environ)
    else:
        raise ValueError("Aufruf: steamweg.py pruefen | nachstellen | probe STARTKETTE")
    # Eingehende Pfade und Argumente werden nie an das Spiel weitergereicht.
    return subprocess.call(["/bin/bash", str(launcher.ROOT / "werkzeuge/spielstarttest.sh"), "kette"],
                           cwd=launcher.ROOT, env=probe_env())


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (ValueError, OSError) as exc:
        sys.exit(f"Start abgelehnt: {exc}")
