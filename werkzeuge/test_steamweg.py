import shlex
import unittest
from unittest.mock import patch

import steamweg as sw


class Steamweg(unittest.TestCase):
    def test_protokoll(self):
        line = '] AppID 2100 adding PID 1 as a tracked process "{}"'
        good = line.format(shlex.join(sw.CHAIN))
        sw.logged_chain([good])
        for log in ([], [good, line.format("unbekannt")], [good.replace("2100", "2101")]):
            with self.assertRaises(ValueError):
                sw.logged_chain(log)

    def test_erwartete_aufrufe(self):
        for command in (sw.CHAIN, sw.CHAIN[len(sw.PREFIX):]):
            sw.validate(command, {"SteamAppId": "2100", "STEAM_COMPAT_DATA_PATH": str(sw.PROFILE)})

    def test_kein_rueckfall(self):
        with patch.dict(sw.os.environ, {"SteamAppId": "2100"}, clear=True), \
                patch.object(sw.subprocess, "call") as call:
            for index in range(len(sw.CHAIN)):
                args = sw.CHAIN.copy()
                args[index] += ".alt"
                with self.subTest(index=index), self.assertRaises(ValueError):
                    sw.main(["probe", *args])
            for args in ([], ["%command%"], sw.CHAIN + ["+map", "l00"], sw.CHAIN * 2):
                with self.assertRaises(ValueError):
                    sw.main(["probe", *args])
            call.assert_not_called()

    def test_umgebung(self):
        for key in ("SteamAppId", "SteamGameId", "STEAM_COMPAT_APP_ID", "STEAM_COMPAT_DATA_PATH",
                    "STEAM_COMPAT_INSTALL_PATH", "STEAM_COMPAT_CLIENT_INSTALL_PATH", "STEAM_COMPAT_SHADER_PATH"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                sw.validate(sw.CHAIN, {"SteamAppId": "2100", key: "fremd"})
        with self.assertRaises(ValueError):
            sw.validate(sw.CHAIN, {})

    def test_neue_pfade(self):
        command, cwd, env = sw.plan()
        self.assertEqual(command[-2:], ["/tmp/probe/privat/duo/mm.exe", "-steam"])
        self.assertEqual(str(cwd), env["STEAM_COMPAT_INSTALL_PATH"])
        self.assertEqual(env["STEAM_COMPAT_DATA_PATH"], "/tmp/probe/privat/proton")
        self.assertEqual(env["STEAM_COMPAT_SHADER_PATH"], "/tmp/probe/privat/shadercache")
        for path in (sw.GAME, sw.PROFILE, sw.CACHE):
            self.assertNotIn(str(path), str((command, cwd, env)))

    def test_kein_direktstart(self):
        with patch.object(sw.subprocess, "Popen") as start, self.assertRaises(ValueError):
            sw.launch_probe()
        start.assert_not_called()

    def test_eingang_uebergibt_nur_feste_probe(self):
        env = {"SteamAppId": "2100", "STEAM_COMPAT_DATA_PATH": str(sw.PROFILE),
               "WINEPREFIX": "/original", "LD_PRELOAD": "/fremd", "PATH": "/fremd"}
        with patch.dict(sw.os.environ, env, clear=True), patch.object(sw.shutil, "which", return_value=True), \
                patch.object(sw.subprocess, "call", return_value=7) as call:
            self.assertEqual(sw.main(["probe", *sw.CHAIN]), 7)
            call.assert_called_once_with(
                ["/bin/bash", str(sw.launcher.ROOT / "werkzeuge/spielstarttest.sh"), "kette"],
                cwd=sw.launcher.ROOT, env={"HOME": str(sw.Path.home()), "PATH": "/usr/bin:/bin"})

    def test_fehlendes_xvfb(self):
        with patch.dict(sw.os.environ, {}, clear=True), patch.object(sw.shutil, "which", return_value=None):
            with self.assertRaises(ValueError):
                sw.probe_env()
