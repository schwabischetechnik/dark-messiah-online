import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import shutil
import tempfile
import unittest
from unittest.mock import patch

import duoprobe as probe
import launcher
from test_launcher import sample


class ProbeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        paths = patch.multiple(launcher, PRIVATE=root, COPY=root/"duo", PFX=root/"proton",
                               ARCHIVE=root/"archiv")
        paths.start()
        self.addCleanup(paths.stop)
        self.saves = root / "duo/mm/SAVE"
        self.saves.mkdir(parents=True)
        self.name = probe.new()["lauf"]
        self.path = self.saves / (self.name + ".sav")
        self.folder = probe.directory(self.name)

    def verify(self):
        return probe.verify(self.name, interval=0)

    def test_roundtrip(self):
        old = self.saves / "duo_test.sav"
        old.write_bytes(b"bestehend")
        self.path.write_bytes(sample([2, 1]))
        report = self.verify()
        self.assertEqual(report, self.verify())
        self.assertEqual(report["spieltest"], "offen")
        self.assertEqual(old.read_bytes(), b"bestehend")
        self.assertEqual(len(list(launcher.ARCHIVE.iterdir())), 1)
        self.assertEqual(probe.compare(self.name)["vergleich"], "offen")
        backup = launcher.ARCHIVE / Path(report["sicherung"]).name
        backup.write_bytes(b"kaputt")
        with self.assertRaisesRegex(ValueError, "Sicherung"):
            probe.checked(self.name)

    def test_cli_restart(self):
        # Jeder Schritt startet einen eigenen Prozess mit einer isolierten Projektwurzel.
        tools = launcher.PRIVATE / "werkzeuge"
        tools.mkdir()
        for module in ("duoprobe", "launcher", "spielstand", "testkopie"):
            shutil.copyfile(Path(__file__).with_name(module + ".py"), tools / (module + ".py"))
        (launcher.PRIVATE / "privat").mkdir()
        saves = launcher.PRIVATE / "privat/duo/mm/SAVE"
        saves.mkdir(parents=True)

        def run(*args, expected=0):
            output = subprocess.run([sys.executable, "-B", str(tools / "duoprobe.py"), *args],
                                    text=True, capture_output=True, timeout=10)
            self.assertEqual(output.returncode, expected, output.stderr)
            return json.loads(output.stdout) if output.stdout else output.stderr

        name = run("neu")["lauf"]
        self.assertIn("angehalten", run("laden", name, expected=1))
        (saves / (name + ".sav")).write_bytes(sample([1, 2]))
        self.assertEqual(run("pruefen", name)["spieltest"], "offen")
        self.assertEqual(run("laden", name)["erst_mit_gast_in_lobby"], "load " + name)
        self.assertEqual(run("vergleich", name, expected=1)["vergleich"], "offen")

    def test_invalid(self):
        for data in (b"JSAV", sample([1]), sample([2]), sample([1, 1]), sample([1, 2, 3])):
            self.path.write_bytes(data)
            with self.assertRaises((ValueError, struct.error)):
                self.verify()
        self.assertFalse(launcher.ARCHIVE.exists())

    def test_overlap(self):
        location = struct.pack("<HHI", 4, 4, 16)
        self.path.write_bytes(sample([1, 2]).replace(location, struct.pack("<HHI", 4, 4, 12)))
        with self.assertRaisesRegex(ValueError, "Überlappende"):
            self.verify()

    def test_stale(self):
        self.path.write_bytes(sample([1, 2]))
        os.utime(self.path, (1, 1))
        with self.assertRaisesRegex(ValueError, "älter"):
            self.verify()

    def test_ambiguous(self):
        with self.assertRaises(ValueError):
            self.verify()
        self.path.write_bytes(sample([1, 2]))
        self.path.with_suffix(".SAV").write_bytes(sample([1, 2]))
        with self.assertRaises(ValueError):
            self.verify()

    def test_alias(self):
        with self.assertRaises(ValueError):
            probe.directory("../duo_0123456789ab")
        target = self.saves / "alt.sav"
        target.write_bytes(sample([1, 2]))
        self.path.symlink_to(target)
        with self.assertRaises(ValueError):
            self.verify()

    def test_changed(self):
        self.path.write_bytes(sample([1, 2]))
        self.verify()
        self.path.write_bytes(sample([2, 1]))
        with self.assertRaisesRegex(ValueError, "geändert"):
            probe.checked(self.name)

    def test_unstable(self):
        self.path.write_bytes(sample([1, 2]))
        with patch.object(probe.time, "sleep", lambda _: self.path.write_bytes(sample([2, 1]))):
            with self.assertRaisesRegex(ValueError, "stabil"):
                self.verify()
        self.assertFalse(launcher.ARCHIVE.exists())

    def test_wait(self):
        def finish(_):
            if not self.path.exists():
                self.path.write_bytes(sample([1, 2]))
        with patch.object(probe.time, "sleep", finish):
            self.assertEqual(probe.verify(self.name, wait=2)["karte"], "l00")

    def test_compare(self):
        self.path.write_bytes(sample([1, 2]))
        self.verify()
        values = {k: k for k in probe.FIELDS}
        values["karte"] = "l00"
        notes = dict(vorher=values, nachher=values.copy(), **dict.fromkeys(probe.CHECKS, True))
        def compare():
            (self.folder / "beobachtung.json").write_text(json.dumps(notes))
            return probe.compare(self.name)
        self.assertEqual(compare()["vergleich"], "stimmt überein")
        notes["nachher"]["gast_inventar"] = values["host_inventar"]
        self.assertEqual(compare()["abweichungen"], ["gast_inventar"])
        notes["beide_spiele_beendet"] = None
        self.assertIn("beide_spiele_beendet", compare()["fehlt"])


if __name__ == "__main__":
    unittest.main()
