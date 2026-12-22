"""Private Windows guest data. Never execute files from invitations."""
import base64
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import shutil
import stat
import tempfile
import urllib.request
import zipfile

import duosync
from launcher import HASHES
from spielstand import require

FILES = ('dmgast.conf', 'eigen.pem', 'partner.pem', 'privat.key')
MODS = [
    ('ModLauncher-Files', '66aca607caa9af05f4e8ca21a2bbc967579d8cdd', '',
     'a076a641c687c99df6540e281eb2f82c21932937b16159d6b9ce900bb1e3912f'),
    ('AdvancedSDK-Mod-Files', 'c5a6fb8f84bf9e6bc4f463b45655d812d1d59e15', '_mods/advanced_sdk',
     '2257d5c4e2ba1b20d5475d2a0bc30b0411d7ba861bec06d9317beb8cd2e6054f'),
    ('Coop-Mod-Files', '04f3c881cc1a6dc96cbffdffbe23147df1abaec0', '_mods/dm_coop',
     '862177b517e88b8ba39de435c9566f08ab7bd136982303aa177bd5ad1b791566'),
]
GAME_NAME = 'Dark Messiah Might and Magic Single Player'


def profile(raw):
    # Accept only the fixed guest configuration produced by profile_erstellen.
    key = r'([A-Za-z0-9+/]{43}=)'
    pattern = (r'\[Interface\]\nAddress = 10\.77\.42\.3/32\nPrivateKey = ' + key +
               r'\n\n\[Peer\]\nPublicKey = ' + key +
               r'\nEndpoint = (\[[a-fA-F0-9:]+\]|[0-9.]+):([0-9]{1,5})'
               r'\nAllowedIPs = 10\.77\.42\.2/32\nPersistentKeepalive = 25\n?')
    match = re.fullmatch(pattern, raw.decode('ascii').replace('\r\n', '\n'))
    require(match, 'Unbekanntes Tunnelprofil. Neue Einladung beim Host anfordern.')
    private, public, host, port = match.groups()
    for value in (private, public):
        decoded = base64.b64decode(value, validate=True)
        require(len(decoded) == 32 and any(decoded), 'Ungültiger Schlüssel')
    ip = ipaddress.ip_address(host.strip('[]'))
    require((ip.version == 6) == host.startswith('[') and 0 < int(port) <= 65535,
            'Ungültiges Relay-Ziel')


def invite(path, root):
    require(path.stat().st_size <= 1024 * 1024, 'Einladung zu groß')
    target = root / 'Zugang'
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    with zipfile.ZipFile(path) as archive, tempfile.TemporaryDirectory(dir=root) as temp:
        names = archive.namelist()
        require(len(names) <= 16 and len(set(names)) == len(names)
                and set(FILES).issubset(names), 'Keine eindeutige Gasteinladung')
        folder = Path(temp) / 'Zugang'
        folder.mkdir(mode=0o700)
        for name in FILES:
            entry = archive.getinfo(name)
            require(0 < entry.file_size <= 16384, 'Ungültige Dateigröße')
            data = archive.read(entry)
            if name == 'dmgast.conf':
                profile(data)
            if name == 'privat.key':
                require(data.startswith(b'-----BEGIN ' b'PRIVATE KEY-----'), 'Unbekannter Schlüsseltyp')
            (folder / name).write_bytes(data)
        duosync.context(folder, False)
        if target.exists():
            require(all((target / n).read_bytes() == (folder / n).read_bytes() for n in FILES),
                    'Anderer Zugang vorhanden. Nichts überschrieben.')
        else:
            folder.rename(target)
    return 'Einladung geprüft. Weiter mit WireGuard.'


def discover(steam):
    paths = [steam]
    vdf = steam / 'steamapps/libraryfolders.vdf'
    if vdf.is_file():
        paths.extend(Path(x.replace(chr(92)*2, chr(92))) for x in
                     re.findall(r'"path"\s+"([^"]+)"', vdf.read_text(encoding='utf-8', errors='replace')))
    for library in paths:
        apps = library / 'steamapps'
        manifest = apps / 'appmanifest_2100.acf'
        if not manifest.is_file():
            continue
        name = re.search(r'"installdir"\s+"([^"]+)"', manifest.read_text(encoding='utf-8', errors='replace'))
        if name and Path(name[1]).name == name[1]:
            candidate = apps / 'common' / name[1]
            if is_game(candidate):
                return candidate


def is_game(path):
    return all((path / n).is_file() for n in ('mm.exe', 'bin/engine.dll', 'mm/gameinfo.txt'))


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def check_mods(path):
    for name, sha in HASHES.items():
        require((path / name).is_file() and digest(path / name) == sha,
                'Mod-Datei fehlt oder weicht ab: ' + name)
    for name, version in [('advanced_sdk', 'R2-03.23'), ('dm_coop', 'A2-03.23')]:
        info = path / '_mods' / name / 'info.json'
        require(json.loads(info.read_text(encoding='utf-8'))['version'] == version,
                'Mod-Version abweichend: ' + name)


def download(name, commit, dest):
    url = f'https://codeload.github.com/KingDavidW/DarkMessiah-{name}/zip/{commit}'
    with urllib.request.urlopen(url, timeout=40) as response, dest.open('xb') as out:
        while chunk := response.read(1024 * 512):
            require(out.tell() + len(chunk) <= 100 * 1024**2, 'Download zu groß')
            out.write(chunk)


def extract(archive, target, prefix):
    with zipfile.ZipFile(archive) as z:
        for item in z.infolist():
            require(item.filename.startswith(prefix + '/'), 'Falsches Mod-Paket')
            if item.is_dir():
                continue
            parts = item.filename.split('/')[1:]
            require(all(p not in ('', '.', '..') and not p.endswith((' ', '.'))
                        and ':' not in p and chr(92) not in p for p in parts)
                    and not stat.S_ISLNK(item.external_attr >> 16), 'Ungültiger Mod-Pfad')
            file = target.joinpath(*parts)
            file.parent.mkdir(parents=True, exist_ok=True)
            with z.open(item) as src, file.open('wb') as out:
                shutil.copyfileobj(src, out)


def prepare(source, root, report, fetch=download):
    require(is_game(source), 'Einzelspieler-Ordner mit mm.exe auswählen.')
    source, root = source.resolve(), root.resolve()
    require(not root.is_relative_to(source) and not source.is_relative_to(root),
            'Bitte die ursprüngliche Steam-Installation auswählen.')
    final = root / 'Partie'
    require(not final.exists(), 'Partie existiert bereits. Keine Dateien ersetzt.')
    root.mkdir(parents=True, exist_ok=True)
    total = 0
    for p in source.rglob('*'):
        info = p.lstat()
        require(not p.is_symlink() and not getattr(info, 'st_file_attributes', 0) & 1024,
                'Verknüpfung im Spielordner. Kopieren abgebrochen.')
        total += info.st_size
    needed = 2 * total + 512 * 1024**2
    require(shutil.disk_usage(root).free >= needed,
            f'Mindestens {needed / 1024**3:.1f} GiB freier Platz erforderlich.')
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        tmp = Path(tmp)
        for name, commit, directory, sha in MODS:
            report('Lade und prüfe ' + name)
            archive = tmp / (name + '.zip')
            fetch(name, commit, archive)
            require(digest(archive) == sha, 'Archiv geändert. Installation gestoppt: ' + name)
        stage = tmp / 'Partie'
        backup, game = stage / 'Sicherung', stage / 'Spiel'
        report('Sichere die vollständige Installation …')
        shutil.copytree(source, backup)
        report('Erstelle getrennte Spielkopie …')
        shutil.copytree(backup, game, ignore=lambda folder, names: [
            n for n in names if n.lower() in ('save', '_mods') or n.lower().endswith('.sav')])
        for name, commit, directory, _ in MODS:
            extract(tmp / (name + '.zip'), game / directory, f'DarkMessiah-{name}-{commit}')
        check_mods(game)
        settings = game / '_mods/core/user_settings.json'
        settings.write_text(json.dumps({'ignore': ['test_mod'],
                                        'load_order': ['advanced_sdk', 'dm_coop']}), encoding='utf-8')
        info = game / '_mods/dm_coop/info.json'
        config = json.loads(info.read_text(encoding='utf-8'))
        config['launch_parameters'] = ['-insecure', '+map_background none', '-nomaster',
                                       '+sv_lan 1', '-console', '-condebug']
        info.write_text(json.dumps(config, indent=2), encoding='utf-8')
        stage.rename(final)
    return 'Sicherung und Spielkopie bereit. Beide Mod-Versionen stimmen.'
