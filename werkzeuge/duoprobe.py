"""Lokale LAN-Probe. Keine Eingaben ins Spiel, keine Schreibzugriffe auf SAV-Dateien des Spiels."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import sys
import time
import uuid

import launcher
from spielstand import players, require


def directory(name):
    launcher.safe_storage()
    require(re.fullmatch(r"duo_[0-9a-f]{12}", name), "Ungültige Laufkennung")
    root = launcher.PRIVATE / "proben"
    folder = root / name
    require(not root.is_symlink() and not folder.is_symlink(), "Verknüpfung abgelehnt")
    return folder


def write(path, data):
    with path.open("x", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.write("\n")


def read(path):
    require(not path.is_symlink() and path.is_file(), f"Datei fehlt oder verlinkt: {path.name}")
    data = json.loads(path.read_text(encoding="utf-8"))
    require(isinstance(data, dict), "JSON-Objekt erwartet")
    return data


FIELDS = ("karte", "welt", "host_position", "host_inventar", "host_faehigkeiten",
          "gast_position", "gast_inventar", "gast_faehigkeiten")
CHECKS = ("beide_vorher_verbunden", "beide_spiele_beendet", "beide_neu_gestartet",
          "gemeinsam_geladen", "beide_nachher_verbunden")


def new():
    name = "duo_" + uuid.uuid4().hex[:12]
    folder = directory(name)
    saves = launcher.COPY / "mm/SAVE"
    require(saves.is_dir(), "SAVE der Testkopie fehlt")
    require(all(p.stem.lower() != name for p in saves.iterdir()), "Name schon belegt")
    folder.parent.mkdir(mode=0o700, exist_ok=True)
    folder.mkdir(mode=0o700)
    # Dieselbe Dateisystem-Uhr wie für die SAV, auch bei groben Zeitstempeln.
    write(folder / "start.json", {"lauf": name, "start_ns": folder.stat().st_mtime_ns})
    blank = dict.fromkeys(FIELDS, "")
    write(folder / "beobachtung.json", {"vorher": blank, "nachher": blank,
                                       **dict.fromkeys(CHECKS), "notiz": ""})
    return {"lauf": name, "host_einmalig": "save " + name,
            "protokoll": str(folder / "beobachtung.json")}


def locate(name):
    matches = [p for p in (launcher.COPY / "mm/SAVE").iterdir()
               if p.name.lower() == name + ".sav"]
    require(len(matches) == 1, "Genau eine neue SAV im SAVE-Ordner der Kopie erwartet")
    path = matches[0]
    require(path.is_file() and not path.is_symlink(), "Keine reguläre SAV")
    return path


def snapshot(name, start):
    path = locate(name)
    before = path.stat()
    require(before.st_mtime_ns >= start, "SAV älter als Lauf")
    data = path.read_bytes()
    after = path.stat()
    require((before.st_ino, before.st_mtime_ns, before.st_size) ==
            (after.st_ino, after.st_mtime_ns, len(data)), "SAV wird geschrieben")
    level, rows = players(data)
    require([r[0] for r in rows] == [1, 2], f"Spielerplätze gefunden: {[r[0] for r in rows]}")
    return {"id": "duo/" + path.name, "karte": level, "mtime_ns": before.st_mtime_ns,
            "sha256": hashlib.sha256(data).hexdigest(),
            "spieler": [{"platz": s, "bytes": n, "offset": pos} for s, n, _, pos in rows]}


def verify(name, wait=0, interval=1):
    folder = directory(name)
    start = read(folder / "start.json")
    require(start.get("lauf") == name and type(start.get("start_ns")) is int, "Lauf ungültig")
    report = folder / "datei.json"
    if report.exists():
        return checked(name)
    deadline = time.monotonic() + wait
    while True:
        try:
            result = snapshot(name, start["start_ns"])
            time.sleep(interval)
            require(result == snapshot(name, start["start_ns"]), "SAV noch nicht stabil")
            break
        except (ValueError, KeyError, OSError, struct.error):
            if time.monotonic() >= deadline:
                raise
            time.sleep(interval)
    backup = launcher.transfer(Path(launcher.DEFAULTS["spiel"]), result["id"])
    require(backup["sha256"] == result["sha256"], "SAV beim Sichern geändert, erneut prüfen")
    result.update(sicherung=backup["id"], spieltest="offen")
    write(report, result)
    return result


def checked(name):
    folder = directory(name)
    report = read(folder / "datei.json")
    current = snapshot(name, read(folder / "start.json")["start_ns"])
    require(all(report.get(k) == v for k, v in current.items()), "SAV seit Prüfung geändert")
    archive = report["sicherung"]
    require(isinstance(archive, str) and archive.startswith("archiv/"), "Sicherung ungültig")
    saved = launcher.select(Path(launcher.DEFAULTS["spiel"]), archive)
    require(hashlib.sha256(saved.read_bytes()).hexdigest() == current["sha256"],
            "Sicherung verändert")
    return report


def compare(name):
    report = checked(name)
    notes = read(directory(name) / "beobachtung.json")
    missing, differences = [], []
    for key in CHECKS:
        if notes.get(key) is False:
            differences.append(key)
        elif notes.get(key) is not True:
            missing.append(key)
    before, after = notes.get("vorher"), notes.get("nachher")
    require(isinstance(before, dict) and isinstance(after, dict), "Beobachtungen fehlen")
    for field in FIELDS:
        a, b = before.get(field), after.get(field)
        if not all(isinstance(v, str) and v.strip() for v in (a, b)):
            missing.append(field)
        elif a.strip() != b.strip() or (field == "karte" and a.strip() != report["karte"]):
            differences.append(field)
    for key in ("position", "inventar"):
        if str(before.get("host_" + key)).strip() == str(before.get("gast_" + key)).strip():
            missing.append("unterscheidbare_" + key)
    return {"quelle": "manuelle Beobachtungen", "abweichungen": differences, "fehlt": missing,
            "vergleich": "abweichend" if differences else "offen" if missing else "stimmt überein"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("neu")
    for action in ("pruefen", "laden", "vergleich"):
        sub = commands.add_parser(action)
        sub.add_argument("lauf")
        if action == "pruefen":
            sub.add_argument("--warten", type=int, default=0, metavar="SEKUNDEN")
    args = parser.parse_args()
    if args.action == "neu":
        result = new()
    elif args.action == "pruefen":
        require(0 <= args.warten <= 3600, "Wartezeit 0 bis 3600 Sekunden")
        result = verify(args.lauf, args.warten)
    elif args.action == "laden":
        checked(args.lauf)
        result = {"erst_mit_gast_in_lobby": "load " + args.lauf}
    else:
        result = compare(args.lauf)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return int(bool(result.get("abweichungen") or result.get("fehlt")))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError, struct.error) as error:
        sys.exit(f"Probe angehalten: {error}")
