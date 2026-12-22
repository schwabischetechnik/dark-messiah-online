"""Erstellt eine private, eigenständige LAN-Testkopie. Kein Update vorhandener Ordner."""
from hashlib import sha256
from pathlib import Path
import shutil
import json
from spielstand import GAME, require

DEST = Path(__file__).resolve().parents[1]/'privat'/'duo'
ENGINE = '312e58ad75cc5214fb1075b6cc03a6a90f7c431c11cd0fb87eaa7d2a57a3080d'


def duo_engine(data):
    require(sha256(data).hexdigest() == ENGINE, 'Andere Engine-Version')
    # IsValidSave: maximal zwei statt maximal ein erlaubter Client.
    # Alle anderen Prüfungen, insbesondere der Zustand des Hosts, bleiben erhalten.
    offset = 0xd6460
    require(data[offset:offset+9] == bytes.fromhex('83 3d 60 f7 68 20 01 7e 1d'),
            'Unerwartete Speicherprüfung')
    return data[:offset+6] + b'\x02' + data[offset+7:]


def build(game=GAME, dest=DEST):
    patched = duo_engine((game/'bin/engine.dll').read_bytes())
    require(not dest.exists(), f'{dest} existiert bereits')
    dest.parent.mkdir(mode=0o700, exist_ok=True)
    shutil.copytree(game, dest, ignore=shutil.ignore_patterns(
        '.git', '*.mdmp', 'SAVE', '*.sav', '*.log'))
    (dest/'mm/SAVE').mkdir()
    engine = dest/'bin/engine.dll'
    require(sha256(engine.read_bytes()).hexdigest() == ENGINE, 'Kopie abweichend')
    engine.write_bytes(patched)
    # Nur die Kopie für den LAN-Test konfigurieren.
    mod = dest/'_mods/dm_coop'
    info = mod/'info.json'
    settings = json.loads(info.read_text())
    settings['launch_parameters'] = ['-insecure', '+map_background none',
                                     '-nomaster', '+sv_lan 1', '-console', '-condebug']
    info.write_text(json.dumps(settings, indent=4))
    cfg = mod/'content/cfg'
    for name in ['listenserver.cfg', 'server.cfg']:
        path = cfg/name
        path.write_text(path.read_text().replace('sv_lan 0', 'sv_lan 1')+'\nsv_lan 1\n')
    for folder in [cfg, dest/'mm/cfg']:
        for name, commands in {
            'duo_sichern': 'status\ngetpos\nsave duo_test',
            'duo_laden': 'load duo_test',
            'duo_status': 'status\ngetpos\nent_fire player DumpInventory',
        }.items():
            (folder/(name+'.cfg')).write_text('echo '+name+'\n'+commands+'\n')
    return dest, sha256(engine.read_bytes()).hexdigest()


if __name__ == '__main__':
    print(*build())
