"""Lokale Launcher-Funktionen. Keine Schreibzugriffe auf die Steam-Installation."""
import argparse
import configparser
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import uuid

import spielstand
import testkopie

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = ROOT / "privat"
COPY = PRIVATE / "duo"
PFX = PRIVATE / "proton"
ARCHIVE = PRIVATE / "sicherungen"
CONFIG = PRIVATE / "launcher.json"
STEAM = spielstand.GAME.parents[2]
PROTON = STEAM / "steamapps/common/Proton - Experimental/proton"
DEFAULTS = {"rolle": "host", "netz": "lan", "adresse": "", "spiel": str(spielstand.GAME)}
HASHES = {
    "mm.exe": "74bb913ef6fc259d8eaa18eae317d9cf1b36c6be905a8f82a065b049e709ec69",
    "_mods/advanced_sdk/bin/client_sdk.dll": "a15b474633f0ee29e35e0a037203ebca5e18b022dd45d5c61800be6e4f154bc3",
    "_mods/advanced_sdk/bin/server_sdk.dll": "cec5327a05f7a461ba34784d267877797301ab844c91f5a927a73aad68290b9d",
    "_mods/dm_coop/bin/dmcoop_client.dll": "713cd67615efec9169967d59422d679d2d427824d62a149d651d3455b1f61385",
    "_mods/dm_coop/bin/dmcoop_server.dll": "4d94721adae27a38e63be16b48e5e8c5e0944d3b4c6fa2e8eeb1b14b7d8c3209",
}
DUO_HASH = "13f5accca23a1cbf91ffe282bfd9147c96cb281d73efb4da3805c56652246e60"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def validate(cfg):
    check(isinstance(cfg, dict) and cfg.keys() == DEFAULTS.keys()
          and all(isinstance(v, str) for v in cfg.values()), "Ungültige Einstellungen")
    check(cfg["rolle"] in ("host", "gast") and cfg["netz"] in ("lan", "relay"), "Ungültige Auswahl")
    if cfg["adresse"]:
        ip = ipaddress.IPv4Address(cfg["adresse"])
        check(any(ip in ipaddress.ip_network(n) for n in
                  ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")), "Private LAN-Adresse erforderlich")
    game = Path(cfg["spiel"])
    check(game.is_absolute() and not PRIVATE.resolve().is_relative_to(game.resolve())
          and not game.resolve().is_relative_to(PRIVATE.resolve()), "Ungültiger Steam-Spielordner")
    return cfg


def settings():
    if CONFIG.exists():
        return validate(json.loads(CONFIG.read_text()))
    candidates = discover()
    return validate(dict(DEFAULTS, spiel=candidates[0]) if len(candidates) == 1 else DEFAULTS.copy())


def write_settings(cfg):
    validate(cfg)
    PRIVATE.mkdir(exist_ok=True, mode=0o700)
    with tempfile.NamedTemporaryFile(dir=PRIVATE, mode="w", delete=False) as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    os.replace(f.name, CONFIG)
    return cfg


def inspect_game(path, copy=False):
    issues = []
    versions = {}
    files = {**HASHES, "bin/engine.dll": DUO_HASH if copy else testkopie.ENGINE}
    for name, digest in files.items():
        file = path / name
        if not file.is_file():
            issues.append("Fehlt: " + name)
        elif hashlib.sha256(file.read_bytes()).hexdigest() != digest:
            issues.append("Abweichende Datei: " + name)
    for mod, expected in (("advanced_sdk", "R2-03.23"), ("dm_coop", "A2-03.23")):
        try:
            version = json.loads((path / "_mods" / mod / "info.json").read_text())["version"]
            versions[mod] = version
            if version != expected:
                issues.append(f"{mod} erwartet {expected}")
        except (OSError, KeyError, TypeError, ValueError):
            issues.append("Mod-Information fehlt oder ist ungültig: " + mod)
    try:
        info = json.loads((path / "_mods/core/user_settings.json").read_text())
        order = info["load_order"]
        check(isinstance(order, list) and order.index("advanced_sdk") < order.index("dm_coop")
              and not {"advanced_sdk", "dm_coop"}.intersection(info.get("ignore", [])), "Mod-Reihenfolge")
    except (OSError, KeyError, TypeError, ValueError):
        issues.append("Im wiltOS-Launcher Advanced SDK vor Co-op aktivieren")
    if copy:
        if not (PFX / "pfx/drive_c").is_dir():
            issues.append("Proton-Profil fehlt")
        if not os.access(PROTON, os.X_OK):
            issues.append("Proton Experimental fehlt")
        for cmd in ("sichern", "laden", "status"):
            if not (path / f"mm/cfg/duo_{cmd}.cfg").is_file():
                issues.append("Fehlender Testbefehl: " + cmd)
    return {"bereit": not issues, "fehler": issues, "versionen": versions}


def safe_storage():
    for path in (PRIVATE, COPY, PFX, ARCHIVE, COPY / "mm", COPY / "mm/SAVE"):
        check(not path.is_symlink(), "Verknüpfung am privaten Speicherort abgelehnt")


def catalog(game):
    safe_storage()
    sources = {"duo": COPY / "mm/SAVE", "steam": game / "mm/SAVE", "archiv": ARCHIVE}
    for origin, folder in sources.items():
        if folder.is_dir():
            for path in sorted(folder.iterdir()):
                if path.suffix.lower() == ".sav" and not path.is_symlink() and path.is_file():
                    yield origin, path


def analyze(data):
    level, rows = spielstand.players(data)
    slots = [r[0] for r in rows]
    return {"karte": level, "plaetze": slots, "duo": slots == [1, 2]}


def saves(game):
    entries = []
    for origin, path in catalog(game):
        item = {"id": origin + "/" + path.name, "duo": False, "zeit": 0}
        try:
            item["zeit"] = int(path.stat().st_mtime)
            item.update(analyze(path.read_bytes()))
        except (ValueError, KeyError, OSError, struct.error) as error:
            item["fehler"] = str(error)
        entries.append(item)
    return sorted(entries, key=lambda x: x["zeit"], reverse=True)


def select(game, identifier):
    for origin, path in catalog(game):
        if identifier == origin + "/" + path.name:
            return path
    raise ValueError("Spielstand nicht gefunden")


def transfer(game, identifier, restore=False):
    src = select(game, identifier)
    data = src.read_bytes()
    meta = analyze(data)
    digest = hashlib.sha256(data).hexdigest()
    if restore:
        check(identifier.startswith("archiv/") and src.stem.endswith("_" + digest),
              "Sicherung fehlt oder ihre Prüfsumme stimmt nicht")
        check(meta["duo"], "Zum Wiederherstellen ist ein Duo-Stand erforderlich")
        folder, source = COPY / "mm/SAVE", "duo"
        check(folder.is_dir(), "Testkopie fehlt")
        name = "duo_" + uuid.uuid4().hex[:12] + ".sav"
    else:
        check(not identifier.startswith("archiv/"), "Bereits im Archiv")
        folder, source = ARCHIVE, "archiv"
        folder.mkdir(mode=0o700, exist_ok=True)
        name = f"{src.stem[:48]}_{time.time_ns()}_{digest}.sav"
    target = folder / name
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        stage = Path(temp) / "stand"
        stage.write_bytes(data)
        check(stage.read_bytes() == data, "Kopie fehlerhaft")
        os.link(stage, target)
    return {"id": source + "/" + name, "sha256": digest, **meta}


def capture(args):
    try:
        return subprocess.check_output(args, stderr=subprocess.DEVNULL, text=True, timeout=3).strip()
    except (OSError, subprocess.SubprocessError):
        return None


def connection(cfg):
    host = cfg["rolle"] == "host"
    result = {"netz": cfg["netz"], "spielhost": "ungeprüft", "route": None}
    if cfg["netz"] == "lan":
        if not host and cfg["adresse"]:
            route = capture(["ip", "-j", "route", "get", cfg["adresse"]])
            if route:
                info = json.loads(route)[0]
                result["route"] = info.get("dev") not in ("lo", "dmhost", "dmgast")
        return result
    interface = "dmhost" if host else "dmgast"
    peer = "10.77.42.3" if host else "10.77.42.2"
    own = "10.77.42.2" if host else "10.77.42.3"
    result.update(profil="keine lokale Profildatei", handshake_sekunden=None)
    profile = PRIVATE / "zugang" / (interface + ".conf")
    if profile.is_file():
        try:
            config = configparser.ConfigParser(interpolation=None)
            config.read_string(profile.read_text())
            endpoint = config["Peer"]["Endpoint"]
            address, port = endpoint.rsplit(":", 1)
            family = ipaddress.ip_address(address.strip("[]")).version
            check(config["Interface"]["Address"] == own + "/32"
                  and config["Peer"]["AllowedIPs"] == peer + "/32"
                  and (port == "51820" if family == 6 else
                       port.isascii() and port.isdecimal() and 1 <= int(port) <= 65535),
                      "Falsches Profil")
            result.update(profil="passende Adressen", transport="IPv" + str(family), endpoint_port=int(port))
        except (ValueError, KeyError, configparser.Error, OSError):
            result["profil"] = "ungültig"
    route = capture(["ip", "-j", "route", "get", peer])
    if route:
        info = json.loads(route)[0]
        result["route"] = info.get("dev") == interface and info.get("prefsrc") == own
    handshake = capture(["wg", "show", interface, "latest-handshakes"])
    if handshake and len(handshake.split()) == 2:
        stamp = int(handshake.split()[1])
        if stamp:
            result["handshake_sekunden"] = max(0, int(time.time()) - stamp)
    return result


def prepare(game, apply):
    safe_storage()
    required = []
    profile = game.parents[1] / "compatdata/2100" if len(game.parents) > 1 else Path("/nonexistent")
    if not (profile / "pfx/drive_c").is_dir():
        profile = STEAM / "steamapps/compatdata/2100"
    if not COPY.exists():
        check(inspect_game(game)["bereit"], "Originalinstallation zuerst prüfen")
        required.append((game, COPY))
    if not PFX.exists():
        check((profile / "pfx/drive_c").is_dir(), "Steam-Profil fehlt")
        required.append((profile, PFX))
    size = sum(p.stat().st_size for src, _ in required
               for p in src.rglob("*") if not p.is_symlink() and p.is_file())
    plan = {"ziele": [str(dst) for _, dst in required], "bytes_ca": size,
            "frei": shutil.disk_usage(PRIVATE if PRIVATE.exists() else ROOT).free}
    if apply and required:
        check(plan["frei"] > size + 256 * 1024**2, "Zu wenig freier Speicher")
        PRIVATE.mkdir(mode=0o700, exist_ok=True)
        for src, dst in required:
            with tempfile.TemporaryDirectory(dir=PRIVATE) as temp:
                staging = Path(temp) / dst.name
                if dst == COPY:
                    check(not any(p.is_symlink() for p in game.rglob("*")),
                          "Verknüpfungen im Spielordner vor dem Kopieren prüfen")
                    testkopie.build(game, staging)
                else:
                    shutil.copytree(src, staging, symlinks=True)
                check(not dst.exists(), "Ziel existiert bereits")
                staging.rename(dst)
        plan["erstellt"] = True
    plan["testkopie"] = inspect_game(COPY, True)
    return plan


def command(cfg, mode, identifier=None):
    if mode == "menue":
        return []
    if mode == "beitreten":
        check(cfg["rolle"] == "gast", "Zum Beitreten Gast auswählen")
        address = "10.77.42.2" if cfg["netz"] == "relay" else cfg["adresse"]
        check(address, "LAN-Adresse des Hosts fehlt")
        return ["connect", str(ipaddress.IPv4Address(address)) + ":27015"]
    check(cfg["rolle"] == "host", "Nur der Host startet die Kampagne")
    if mode == "neu":
        return ["map", "l00"]
    check(identifier and identifier.startswith("duo/"), "Duo-Stand aus der Testkopie auswählen")
    path = select(Path(cfg["spiel"]), identifier)
    check(re.fullmatch(r"[a-zA-Z0-9_-]{1,60}", path.stem), "Ungeeigneter Dateiname")
    check(analyze(path.read_bytes())["duo"], "Beide Spielerplätze erforderlich")
    return ["load", path.stem]


def launch(cfg, args):
    game = Path(cfg["spiel"])
    role = "gast" if args.modus == "beitreten" else "host"
    if args.modus != "menue":
        cfg = {**cfg, "rolle": role}
    cmd = command(cfg, args.modus, args.stand)
    net = connection(cfg)
    checks = inspect_game(COPY, True)
    issues = checks["fehler"]
    if cmd and (cfg["netz"] == "relay" or cfg["rolle"] == "gast") and not net["route"]:
        issues.append("Passende lokale Route fehlt")
    if args.modus == "fortsetzen" and args.automatisch:
        issues.append("Gemeinsam laden erst nach dem Beitritt in der Lobby")
    script = ROOT / "werkzeuge/duo-start.sh"
    argv = ["bash", str(script)]
    if cmd and args.automatisch:
        argv.extend(["+" + cmd[0], cmd[1]])
    result = {"rolle": cfg["rolle"], "konsole": " ".join(cmd), "verbindung": net,
              "startargumente": argv[2:], "fehler": issues, "gestartet": False}
    if not args.ausfuehren:
        return result
    check(not issues, ", ".join(issues))
    if args.modus == "fortsetzen":
        result["sicherung"] = transfer(game, args.stand)
    with (PRIVATE / "start.log").open("ab") as log:
        proc = subprocess.Popen(argv, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                                stdin=subprocess.DEVNULL, start_new_session=True)
    return {**result, "gestartet": True, "pid": proc.pid, "spielstatus": "ungeprüft"}


def discover():
    """Lokale Steam-Bibliotheken ohne Netzwerkzugriff durchsuchen."""
    found = {}
    for root in (STEAM, Path.home()/".local/share/Steam",
                 Path.home()/".var/app/com.valvesoftware.Steam/.local/share/Steam"):
        libraries = [root]
        manifest = root / "steamapps/libraryfolders.vdf"
        if manifest.is_file():
            for value in re.findall(r'"path"\s+"([^"]+)"', manifest.read_text(errors="replace")):
                if Path(value).is_absolute():
                    libraries.append(Path(value))
        for library in libraries:
            candidate = library / "steamapps/common" / spielstand.GAME.name
            if (candidate / "mm.exe").is_file():
                found.setdefault(candidate.resolve(), str(candidate))
    return list(found.values())


def tunnel(cfg, operation, apply):
    """Nur feste, vom System verwaltete WireGuard-Profile verwenden."""
    check(cfg["netz"] == "relay", "Zuerst Privates Relay auswählen")
    interface = "dmhost" if cfg["rolle"] == "host" else "dmgast"
    method = {"verbinden": "start", "trennen": "stop"}[operation]
    unit = "wg-quick@" + interface + ".service"
    result = {"dienst": unit, "aktion": method, "ausgefuehrt": False}
    if apply:
        # Keine benutzerdefinierten Dateien oder Shell-Hooks als root ausführen.
        process = subprocess.run(["systemctl", method, unit], stdin=subprocess.DEVNULL,
                                 capture_output=True, timeout=90)
        check(process.returncode == 0, "Systemdienst nicht verfügbar oder Berechtigung fehlt")
        result.update(ausgefuehrt=True, verbindung=connection(cfg))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ("status", "pruefen", "staende", "verbindung"):
        sub.add_parser(name)
    sub.add_parser("suchen")
    wg = sub.add_parser("tunnel")
    wg.add_argument("aktion", choices=["verbinden", "trennen"])
    wg.add_argument("--ausfuehren", action="store_true")
    setup = sub.add_parser("einrichten")
    setup.add_argument("--ausfuehren", action="store_true")
    for name in ("sichern", "wiederherstellen"):
        sub.add_parser(name).add_argument("stand")
    prefs = sub.add_parser("einstellungen")
    prefs.add_argument("--rolle", choices=["host", "gast"])
    prefs.add_argument("--netz", choices=["lan", "relay"])
    prefs.add_argument("--adresse")
    prefs.add_argument("--spiel")
    prefs.add_argument("--standard", action="store_true")
    start = sub.add_parser("start")
    start.add_argument("modus", choices=["menue", "neu", "fortsetzen", "beitreten"])
    start.add_argument("--stand")
    start.add_argument("--automatisch", action="store_true", help="Experimentelle Startparameter")
    start.add_argument("--ausfuehren", action="store_true", help="Ohne diese Option nur Vorschau")
    args = parser.parse_args()
    safe_storage()
    action = args.action
    if action == "einstellungen" and args.standard:
        return write_settings(DEFAULTS)
    if action == "suchen":
        return {"installationen": discover()}
    cfg = settings()
    if action == "tunnel":
        return tunnel(cfg, args.aktion, args.ausfuehren)
    game = Path(cfg["spiel"])
    if action == "einstellungen":
        change = {k: v for k, v in vars(args).items() if k in DEFAULTS and v is not None}
        if "spiel" in change:
            path = Path(change["spiel"]).expanduser().resolve()
            check((path / "mm.exe").is_file(), "Spielordner nicht gefunden")
            change["spiel"] = str(path)
        return write_settings({**cfg, **change}) if change else cfg
    if action == "einrichten":
        return prepare(game, args.ausfuehren)
    if action == "staende":
        return saves(game)
    if action in ("sichern", "wiederherstellen"):
        return transfer(game, args.stand, action == "wiederherstellen")
    if action == "verbindung":
        return connection(cfg)
    if action == "start":
        return launch(cfg, args)
    report = {"steam": inspect_game(game), "testkopie": inspect_game(COPY, True)}
    if action == "status":
        report["einstellungen"] = cfg
        report["verbindung"] = connection(cfg)
        report["letztes_duo"] = next((s for s in saves(game)
                                     if s["id"].startswith("duo/") and s["duo"]), None)
    return report


if __name__ == "__main__":
    os.umask(0o077)
    try:
        print(json.dumps(main(), indent=2, ensure_ascii=False))
    except (ValueError, KeyError, OSError, struct.error, shutil.Error, subprocess.TimeoutExpired) as exc:
        print(json.dumps({"fehler": str(exc)}, ensure_ascii=False), file=sys.stderr)
        sys.exit(1)
