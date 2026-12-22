"""Privates ZIP für genau einen Windows-Gast. Keine Spielstände oder Hostschlüssel."""
import os
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
GUEST = ROOT / "privat/duosync/gast"
FILES = ("start.cmd", "netztest.cmd", "duosync.py", "gastnetz.py", "spielstand.py",
         "eigen.pem", "partner.pem", "privat.key")
README = """Dark Messiah Online – privater Netztest

Nur für den vorgesehenen Gast. Dieses unverschlüsselte Paket enthält persönliche
Schlüssel. Nicht veröffentlichen. In einen eigenen lokalen Ordner entpacken.

1. WireGuard für Windows installieren (https://www.wireguard.com/install/).
   dmgast.conf als Tunnel importieren und aktivieren.
2. Python 3.11 oder neuer mit Python-Launcher installieren.
   Im Terminal mit py -3 --version prüfen.
3. Sobald der Host bereit ist, netztest.cmd einmal starten. Das Spiel und
   start.cmd während dieses Tests geschlossen lassen. Erwartet werden eine
   Antwort auf UDP 27015, keine Antwort auf UDP 27016 und eine bestätigte
   TLS-Testdatei auf TCP 27017. Die Testdatei wird automatisch entfernt.
4. Zum Spielen den Tunnel aktiv lassen. Wenn der Host die Partie gestartet
   hat, in der Spielkonsole connect 10.77.42.2:27015 eingeben.
5. start.cmd ist nur für die spätere Spielstandsicherung. Erst auf Absprache
   während einer echten Partie verwenden. Beenden mit Strg+C.
6. Den WireGuard-Tunnel nach der Partie deaktivieren.

Spiel und Mods sind separat erforderlich. Keine Passwörter oder Schlüssel
zurückschicken. Für die Fehlersuche reicht die Meldung aus dem Netztest.
"""


def build():
    os.umask(0o077)
    target = ROOT / "privat/Dark-Messiah-Gast.zip"
    sources = {name: GUEST / name for name in FILES}
    sources["dmgast.conf"] = ROOT / "privat/zugang/dmgast.conf"
    for path in sources.values():
        if path.resolve(strict=True) != path or not path.is_file():
            raise ValueError(f"Unzulässige Datei {path.name}")
    with zipfile.ZipFile(target, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, path in sources.items():
            archive.write(path, name)
        archive.writestr("LIESMICH.txt", README.replace("\n", "\r\n").encode("utf-8-sig"))
    with zipfile.ZipFile(target) as archive:
        if archive.testzip() or set(archive.namelist()) != set(sources) | {"LIESMICH.txt"}:
            raise ValueError("Fehlerhaftes ZIP")
    return target


if __name__ == "__main__":
    print(build())
