"""Startgrenzen ohne laufenden Steam-Client."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import steamclient as client


class SteamClientTests(unittest.TestCase):
    def test_manifest(self):
        data = ('"appid" "2100"\n"installdir" "Duo"\n'
                '"LastOwner" "123"\n"StateFlags" "4"\n')
        self.assertNotIn("LastOwner", client.manifest(data, 2100, "Duo"))
        for bad in (data + data, data.replace("2100", "999"), data.replace("Duo", "../Duo"),
                    data.replace('"4"', '"6"')):
            with self.assertRaises(ValueError):
                client.manifest(bad, 2100, "Duo")

    def test_no_session(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            home = root / "home"
            steam = home / ".steam/debian-installation"
            apps = steam / "steamapps"
            for name in ("config", "userdata", "steamapps/compatdata/2100",
                         "steamapps/common/Duo", "steamapps/shadercache/2100"):
                path = steam / name
                path.mkdir(parents=True)
                (path / "private").write_bytes(b"synthetisch")
            (steam / "steam.sh").touch()
            (steam / "ssfn123").touch()
            (apps / "appmanifest_2100.acf").write_text(
                '"appid" "2100"\n"installdir" "Duo"\n"StateFlags" "4"\n')
            with patch.multiple(client, HOME=home, STEAM=steam, APPS=apps,
                                CLIENT=["steam.sh"], APPS_BY_ID={2100: "Duo"}):
                dest = client.prepare(root / "test")
                self.assertEqual({p.name for p in dest.rglob("*") if p.is_file()},
                                 {"steam.sh", "appmanifest_2100.acf"})
                self.assertFalse(any((dest / "steamapps/common/Duo").iterdir()))
                with self.assertRaises(FileExistsError):
                    client.prepare(root / "test")

    def test_mounts(self):
        args = client.sandbox(Path("/test/home"), Path("/test/proof"))
        self.assertIn("--unshare-all", args)
        self.assertIn("--clearenv", args)
        self.assertNotIn("--share-net", args)
        self.assertNotIn("/", args)
        self.assertEqual(args[args.index("--overlay-src") + 1], client.launcher.COPY)
        self.assertEqual(args[args.index("--tmp-overlay") + 1], client.GAME)
        self.assertIn(client.GAME / "mm/SAVE", args)
        self.assertNotIn(client.launcher.PFX, args)

    def test_desktop_start(self):
        with patch.object(client.sys, "argv", ["steamclient.py", "desktop"]), \
                patch.object(client.sp, "run") as run:
            client.main()
            run.assert_called_once()
            args = run.call_args.args[0]
            self.assertEqual(args[0], "gnome-terminal")
            self.assertEqual(args[args.index("--") + 1:],
                             ["/usr/bin/python3", "-B", str(Path(client.__file__).resolve()), "start"])

    def test_partie(self):
        with patch.object(client.sys, "argv", ["steamclient.py", "partie"]), \
                patch.object(client.sp, "run") as run:
            client.main()
            self.assertEqual(run.call_args.args[0][-1], "duo")

    def test_private_saves(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            saves = root / "saves"
            saves.mkdir()
            args = client.sandbox(root / "home", root / "proof", saves)
            index = args.index(client.GAME / "mm/SAVE")
            self.assertEqual(args[index-2:index], ["--bind", saves])
            link = root / "link"
            link.symlink_to(saves)
            with self.assertRaises(ValueError):
                client.sandbox(root / "home", root / "proof", link)
            (saves / "alt.sav").touch()
            with self.assertRaises(ValueError):
                client.sandbox(root / "home", root / "proof", saves)
