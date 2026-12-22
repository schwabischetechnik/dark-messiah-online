"""Prüft die Grenzen der Startprobe ohne Steam, X-Server oder Spieldateien."""
from pathlib import Path
import unittest

from PIL import Image

import spielstarttest as probe


class Startprobe(unittest.TestCase):
    def test_varianten(self):
        script = Path(__file__).with_name("duo-start.sh").read_text()
        self.assertEqual(probe.variant_script(script, "basis"), script)
        self.assertEqual(probe.variant_script(script, "bild"), script)
        self.assertEqual(probe.variant_script(script, "steam").replace(" -steam ", " "), script)
        warten = probe.variant_script(script, "warten")
        self.assertEqual(warten.replace(" waitforexitandrun ", " run "), script)
        runtime = probe.variant_script(script, "runtime")
        self.assertEqual(runtime.replace("/tmp/steamrt4/_v2-entry-point --verb=waitforexitandrun -- ", ""), warten)
        self.assertEqual(probe.variant_script(script, "runtime-steam").replace(" -steam ", " "), runtime)
        self.assertEqual(len({probe.variant_script(script, v)
                              for v in ("basis", "steam", "warten", "runtime", "runtime-steam")}), 5)

    def test_unbekannter_aufruf(self):
        with self.assertRaises(SystemExit):
            probe.variant_script("exec steam", "steam")

    def test_pfade(self):
        entry = ["42", "/tmp/probe/privat/duo", "WINEPREFIX=/tmp/probe/privat/proton/pfx/",
                 ("/tmp/probe/privat/duo/mm.exe",)]
        probe.check_paths([entry])
        for index, value in [(1, "/original"), (2, "WINEPREFIX=/original/pfx"),
                             (3, ("/original/mm.exe",))]:
            other = entry.copy()
            other[index] = value
            with self.subTest(index=index), self.assertRaises(SystemExit):
                probe.check_paths([entry, other])

    def test_unbekannte_bilder(self):
        self.assertFalse(probe.matches(Image.new("RGB", (800, 600))))
        self.assertFalse(probe.missing_interface({"1": "Error!"}, Image.new("RGB", (1920, 1080))))


if __name__ == "__main__":
    unittest.main()
