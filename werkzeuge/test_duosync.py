import hashlib
from pathlib import Path
import struct
import tempfile
import unittest

import duosync as sync
from test_launcher import sample


class Stream:
    def __init__(self, data):
        self.data = data
        self.replies = bytearray()

    def recv(self, size):
        size = min(size, 3)
        block, self.data = self.data[:size], self.data[size:]
        return block

    def sendall(self, data):
        self.replies.extend(data)


class SyncTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()
        self.saves = root / "SAVE"
        self.saves.mkdir()
        self.archive = root / "archive"
        self.path = self.saves / "auto.sav"
        self.data = sample([1, 2])
        self.sha = hashlib.sha256(self.data).hexdigest()
        self.name = "1234567890123456789_" + self.sha + ".sav"
        self.header = b"V" + self.name.encode() + struct.pack("!I", len(self.data))

    def test_watch(self):
        self.path.write_bytes(self.data)
        watch = sync.Watch(self.saves, self.archive)
        watch.poll()
        watch.poll()
        self.assertFalse(sync.versions(self.archive))
        for slots in ([1], [1, 1], [2, 1], [1, 2], [2, 1]):
            self.path.write_bytes(sample(slots))
            watch.poll()
            watch.poll()
        self.assertEqual(len(sync.versions(self.archive)), 2)
        self.assertEqual(self.path.read_bytes(), sample([2, 1]))

    def test_unstable(self):
        watch = sync.Watch(self.saves, self.archive)
        self.path.write_bytes(self.data)
        watch.poll()
        self.path.write_bytes(sample([2, 1]))
        watch.poll()
        self.assertFalse(sync.versions(self.archive))
        watch.poll()
        self.assertEqual(len(sync.versions(self.archive)), 1)

    def test_retry(self):
        stream = Stream(self.header + self.data[:-1])
        with self.assertRaises(ValueError):
            sync.receive(stream, self.archive, {})
        self.assertFalse(sync.versions(self.archive))
        self.assertEqual(stream.replies, b"G")
        stream = Stream(self.header + self.data + b"E")
        sync.receive(stream, self.archive, {})
        self.assertEqual(stream.replies, b"G" + self.sha.encode())
        stream = Stream(b"V" + self.name.encode() + b"E")
        sync.receive(stream, self.archive, {})
        self.assertEqual(stream.replies, b"H")
        self.assertEqual((self.archive / self.name).read_bytes(), self.data)

    def test_reject(self):
        for frame in (self.header + sample([2, 1]), self.header[:-4] + b"\xff"*4,
                      b"V" + b"../"*30, b"?", b"V"):
            with self.assertRaises(ValueError):
                sync.receive(Stream(frame), self.archive, {})
            self.assertFalse(sync.versions(self.archive))

    def test_conflict(self):
        sync.store(self.archive, self.name, self.data)
        other = self.name[:20] + "a"*64 + ".sav"
        with self.assertRaisesRegex(ValueError, "Konflikt|konflikt"):
            sync.receive(Stream(b"V" + other.encode()), self.archive, {})
        with self.assertRaises(FileExistsError):
            sync.store(self.archive, self.name, self.data)
        self.assertEqual((self.archive / self.name).read_bytes(), self.data)

    def test_corruption(self):
        sync.store(self.archive, self.name, self.data)
        (self.archive / self.name).write_bytes(sample([2, 1]))
        with self.assertRaisesRegex(ValueError, "Gastarchiv"):
            sync.receive(Stream(b"V" + self.name.encode()), self.archive, {})
        with self.assertRaisesRegex(ValueError, "Hostarchiv"):
            sync.offer(Stream(b"G"), self.archive)

    def test_false_confirmation(self):
        sync.store(self.archive, self.name, self.data)
        with self.assertRaisesRegex(ValueError, "Bestätigung"):
            sync.offer(Stream(b"G" + b"0"*64), self.archive)

    def test_return_to_original_host(self):
        from unittest.mock import patch
        import launcher

        root = self.saves.parent
        guest = root / "gast"
        sync.receive(Stream(self.header + self.data + b"E"), guest, {})
        backup = root / "sicherungen"
        backup.mkdir()
        (backup / self.name).write_bytes((guest / self.name).read_bytes())
        saves = root / "duo/mm/SAVE"
        saves.mkdir(parents=True)
        existing = saves / "original.sav"
        existing.write_bytes(b"bestehend")
        with patch.multiple(launcher, PRIVATE=root, COPY=root / "duo", PFX=root / "proton",
                            ARCHIVE=backup):
            restored = launcher.transfer(root / "steam", "archiv/" + self.name, restore=True)
        self.assertEqual(restored["sha256"], self.sha)
        self.assertEqual((saves / Path(restored["id"]).name).read_bytes(), self.data)
        self.assertEqual(existing.read_bytes(), b"bestehend")
