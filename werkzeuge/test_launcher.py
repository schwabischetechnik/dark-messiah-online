import argparse
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

import launcher as app


def sample(slots):
    """Minimale JSAV-Teststruktur. Keine ausführbare Spielwelt."""
    def num(value):
        return struct.pack("<I", value)

    def field(key, value):
        return struct.pack("<HH", len(value), key) + value

    tokens = b"ETABLE\0classname\0flags\0size\0location\0edictindex\0"
    records = b""
    for slot in slots:
        records += field(0, num(5)) + field(1, b"player\0") + field(2, num(0x80000000))
        records += field(3, num(8)) + field(4, num(slot * 8)) + field(5, num(slot))
    block = struct.pack("<4s5I", b"VALV", 115, len(tokens), 6, len(records), 32)
    block += tokens + records + bytes(32)
    header = field(0, num(1)) + field(0, b"l00\0")
    return (struct.pack("<4s4I", b"JSAV", 115, len(header), 1, 8)
            + b"mapName\0" + header + struct.pack("<260sI", b"l00.hl1", len(block)) + block)


class LauncherTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.game = base / "steam"
        root = base / "privat"
        mocks = patch.multiple(app, PRIVATE=root, COPY=root/"duo", PFX=root/"proton",
                               ARCHIVE=root/"archiv", CONFIG=root/"launcher.json")
        mocks.start()
        self.addCleanup(mocks.stop)
        self.saves = app.COPY / "mm/SAVE"
        self.saves.mkdir(parents=True)
        self.duo = self.saves / "duo_test.sav"
        self.duo.write_bytes(sample([2, 1]))
        self.cfg = dict(app.DEFAULTS, spiel=str(self.game))

    def test_roundtrip(self):
        backup = app.transfer(self.game, "duo/duo_test.sav")
        restored = app.transfer(self.game, backup["id"], True)
        path = app.select(self.game, restored["id"])
        self.assertNotEqual(path, self.duo)
        self.assertEqual(self.duo.read_bytes(), path.read_bytes())
        self.assertEqual(app.command(self.cfg, "fortsetzen", restored["id"]), ["load", path.stem])

    def test_tamper(self):
        backup = app.transfer(self.game, "duo/duo_test.sav")
        app.select(self.game, backup["id"]).write_bytes(sample([1, 2]))
        with self.assertRaises(ValueError):
            app.transfer(self.game, backup["id"], True)

    def test_single_player(self):
        self.duo.write_bytes(sample([1]))
        with self.assertRaises(ValueError):
            app.command(self.cfg, "fortsetzen", "duo/duo_test.sav")
        backup = app.transfer(self.game, "duo/duo_test.sav")
        with self.assertRaises(ValueError):
            app.transfer(self.game, backup["id"], True)

    def test_bad_record(self):
        (self.saves / "broken.sav").write_bytes(b"JSAV")
        result = app.saves(self.game)
        self.assertEqual(sum("fehler" in item for item in result), 1)
        self.assertEqual(sum(item["duo"] for item in result), 1)

    def test_no_arbitrary_path(self):
        (self.saves / "alias.sav").symlink_to(self.duo)
        for name in ("duo/alias.sav", "duo/../duo_test.sav", str(self.duo)):
            with self.assertRaises(ValueError):
                app.transfer(self.game, name)

    def test_no_command_injection(self):
        self.duo.rename(self.saves / "a;quit.sav")
        with self.assertRaises(ValueError):
            app.command(self.cfg, "fortsetzen", "duo/a;quit.sav")

    def test_settings(self):
        app.write_settings(self.cfg)
        for value in ("8.8.8.8", "192.168.10.2;quit", "::1"):
            with self.assertRaises(ValueError):
                app.write_settings(dict(self.cfg, adresse=value))
        self.assertEqual(app.settings(), self.cfg)

    def test_join(self):
        cfg = dict(self.cfg, rolle="gast")
        with self.assertRaises(ValueError):
            app.command(cfg, "beitreten")
        self.assertEqual(app.command(dict(cfg, netz="relay"), "beitreten"),
                         ["connect", "10.77.42.2:27015"])
        self.assertEqual(app.command(dict(cfg, adresse="192.168.1.20"), "beitreten"),
                         ["connect", "192.168.1.20:27015"])

    def test_status(self):
        folder = app.PRIVATE / "zugang"
        folder.mkdir()
        (folder / "dmhost.conf").write_text(
            "[Interface]\nAddress = 10.77.42.2/32\nPrivateKey = SECRET\n"
            "[Peer]\nAllowedIPs = 10.77.42.3/32\nEndpoint = [2001:db8::1]:51820\n")
        with patch.object(app, "capture", side_effect=['[{"dev":"eth0"}]', None]):
            report = app.connection(dict(self.cfg, netz="relay"))
        self.assertEqual(report["transport"], "IPv6")
        self.assertFalse(report["route"])
        self.assertNotIn("SECRET", json.dumps(report))

    def test_relay_ports(self):
        folder = app.PRIVATE / "zugang"
        folder.mkdir()
        for endpoint, expected in (("192.0.2.5:51821", 51821), ("192.0.2.5:51820", 51820),
                                   ("192.0.2.5:0", None), ("192.0.2.5:65536", None),
                                   ("[2001:db8::1]:51821", None)):
            (folder / "dmgast.conf").write_text(
                "[Interface]\nAddress = 10.77.42.3/32\n[Peer]\nAllowedIPs = 10.77.42.2/32\n"
                f"Endpoint = {endpoint}\n")
            with self.subTest(endpoint=endpoint), patch.object(app, "capture", return_value=None):
                report = app.connection(dict(self.cfg, netz="relay", rolle="gast"))
                self.assertEqual(report.get("endpoint_port"), expected)
                if expected is None:
                    self.assertEqual(report["profil"], "ungültig")

    def test_tunnel(self):
        cfg = dict(self.cfg, netz="relay", rolle="gast")
        with patch.object(app.subprocess, "run") as run:
            self.assertEqual(app.tunnel(cfg, "verbinden", False)["dienst"], "wg-quick@dmgast.service")
            run.assert_not_called()
            with self.assertRaises(ValueError):
                app.tunnel(self.cfg, "verbinden", True)
            run.return_value.returncode = 1
            with self.assertRaises(ValueError):
                app.tunnel(cfg, "trennen", True)
            self.assertEqual(run.call_args.args[0], ["systemctl", "stop", "wg-quick@dmgast.service"])

    def test_library(self):
        root = app.PRIVATE / "steam"
        (root / "steamapps").mkdir(parents=True)
        other = app.PRIVATE / "zweite bibliothek"
        game = other / "steamapps/common" / app.spielstand.GAME.name
        game.mkdir(parents=True)
        (game / "mm.exe").touch()
        (root / "steamapps/libraryfolders.vdf").write_text(f'"path" "{other}"')
        with patch.object(app, "STEAM", root):
            self.assertIn(str(game), app.discover())

    def test_preview(self):
        args = argparse.Namespace(modus="neu", stand=None, automatisch=True, ausfuehren=False)
        with patch.object(app.subprocess, "Popen") as run:
            report = app.launch(self.cfg, args)
            self.assertEqual(report["startargumente"], ["+map", "l00"])
            run.assert_not_called()

    def test_block_without_tunnel(self):
        args = argparse.Namespace(modus="beitreten", stand=None, automatisch=False, ausfuehren=True)
        with patch.object(app, "inspect_game", return_value={"fehler": []}), patch.object(app, "capture", return_value=None):
            with self.assertRaisesRegex(ValueError, "Route"):
                app.launch(dict(self.cfg, netz="relay"), args)

    def test_backup_before_launch(self):
        args = argparse.Namespace(modus="fortsetzen", stand="duo/duo_test.sav",
                                  automatisch=False, ausfuehren=True)
        with patch.object(app, "inspect_game", return_value={"fehler": []}), patch.object(app.subprocess, "Popen") as run:
            result = app.launch(self.cfg, args)
            run.assert_called_once()
            self.assertEqual(result["konsole"], "load duo_test")
            self.assertTrue(app.select(self.game, result["sicherung"]["id"]).exists())


if __name__ == "__main__":
    unittest.main()
