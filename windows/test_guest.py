"""Offline Windows assistant checks. No live credentials or Steam needed."""
from pathlib import Path
import base64
import json
import os
import shutil
import socket
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'werkzeuge'))
import guest
import duosync
from test_launcher import sample


def example():
    a, b = [base64.b64encode(os.urandom(32)).decode() for _ in range(2)]
    return (f'[Interface]\nAddress = 10.77.42.3/32\nPrivateKey = {a}\n\n[Peer]\n'
            f'PublicKey = {b}\nEndpoint = 192.0.2.1:51821\n'
            'AllowedIPs = 10.77.42.2/32\nPersistentKeepalive = 25\n').encode()


class GuestTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.root = self.base / 'Data'
        self.game = self.base / 'Steam/steamapps/common/Test Game'
        for name in ('mm.exe', 'mm/gameinfo.txt', 'bin/engine.dll', 'mm/SAVE/old.sav'):
            file = self.game / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(b'original')

    def test_library(self):
        steam = self.base / 'Steam'
        (steam / 'steamapps/appmanifest_2100.acf').write_text('"installdir" "Test Game"')
        self.assertEqual(guest.discover(steam), self.game)
        other = self.base / 'Other/steamapps'
        other.mkdir(parents=True)
        (other / 'libraryfolders.vdf').write_text('"path" "' + str(steam) + '"')
        self.assertEqual(guest.discover(other.parent), self.game)

    def test_profile(self):
        raw = example()
        guest.profile(raw)
        guest.profile(raw.replace(b'192.0.2.1', b'[2001:db8::1]'))
        for data in (raw + b'PostUp = extra', raw.replace(b'10.77.42.2/32', b'0.0.0.0/0'),
                     raw.replace(b'51821', b'99999'), raw.replace(b'10.77.42.3', b'10.77.42.2')):
            with self.assertRaises(ValueError):
                guest.profile(data)

    def test_import_and_tls(self):
        pair = self.base / 'pair'
        duosync.setup(pair)
        path = self.base / 'guest.dmo'
        with zipfile.ZipFile(path, 'x') as z:
            z.writestr('dmgast.conf', example())
            z.writestr('../outside', b'ignore')
            z.writestr('start.cmd', b'ignore')
            for n in guest.FILES[1:]:
                z.write(pair / 'gast' / n, n)
        guest.invite(path, self.root)
        guest.invite(path, self.root)
        folder = self.root / 'Zugang'
        self.assertEqual(set(p.name for p in folder.iterdir()), set(guest.FILES))
        self.assertFalse((self.root / 'outside').exists())
        data = sample([1, 2])
        name = '1234567890123456789_' + duosync.digest(data) + '.sav'
        archive = pair / 'host/staende'
        duosync.store(archive, name, data)
        ctx = duosync.context(pair / 'host', True)
        with socket.socket() as listener:
            listener.bind(('127.0.0.1', 0))
            listener.listen()
            listener.settimeout(8)
            def server():
                conn, _ = listener.accept()
                conn.settimeout(8)
                with ctx.wrap_socket(conn, server_side=True) as secure:
                    duosync.offer(secure, archive)
            with duosync.ThreadPoolExecutor(1) as pool:
                job = pool.submit(server)
                with patch.multiple(duosync, HOST='127.0.0.1', GUEST='127.0.0.1',
                                    PORT=listener.getsockname()[1]):
                    duosync.pull(folder, True)
                job.result()
        self.assertEqual((folder / 'staende' / name).read_bytes(), data)
        (folder / 'dmgast.conf').write_bytes(b'other')
        with self.assertRaises(ValueError):
            guest.invite(path, self.root)
        self.assertEqual((folder / 'dmgast.conf').read_bytes(), b'other')

    def test_invalid_download(self):
        with self.assertRaises(ValueError):
            guest.prepare(self.game, self.root, lambda msg: None,
                          lambda n, c, dest: dest.write_bytes(b'bad'))
        self.assertFalse((self.root / 'Partie').exists())
        self.assertEqual((self.game / 'mm.exe').read_bytes(), b'original')

    def test_archive_path(self):
        path = self.base / 'bad.zip'
        with zipfile.ZipFile(path, 'x') as z:
            z.writestr('test/../outside', b'bad')
        with self.assertRaises(ValueError):
            guest.extract(path, self.root, 'test')
        self.assertFalse((self.base / 'outside').exists())

    def test_mod_copy(self):
        # Only the three explicitly selected, checksummed ZIPs are allowed.
        fixture = os.environ.get('DMO_TEST_ARCHIVES')
        if not fixture:
            self.skipTest('Optional local mod archive test')
        def fetch(name, commit, dest):
            if fixture == 'verified-download':
                guest.download(name, commit, dest)
            else:
                shutil.copyfile(Path(fixture) / (name + '.zip'), dest)
        guest.prepare(self.game, self.root, lambda msg: None, fetch)
        final = self.root / 'Partie'
        self.assertEqual((final / 'Sicherung/mm/SAVE/old.sav').read_bytes(), b'original')
        self.assertFalse((final / 'Spiel/mm/SAVE/old.sav').exists())
        self.assertEqual((self.game / 'mm.exe').read_bytes(), b'original')
        guest.check_mods(final / 'Spiel')
        prefs = json.loads((final / 'Spiel/_mods/core/user_settings.json').read_text())
        self.assertEqual(prefs['load_order'], ['advanced_sdk', 'dm_coop'])
        with self.assertRaises(ValueError):
            guest.prepare(self.game, self.root, print)


if __name__ == '__main__':
    unittest.main()
