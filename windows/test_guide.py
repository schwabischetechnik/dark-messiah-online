"""Guided flow tests. No connection to Steam, WireGuard or a real relay."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import sys
import tkinter as tk

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'werkzeuge'))
import app
from guide import Progress, invitation, recovery


class FlowTests(unittest.TestCase):
    def test_from_scratch(self):
        p = Progress()
        self.assertEqual(p.page(), 'invite')
        p.invited = True
        self.assertEqual(p.page(), 'install')
        p.update_network(True, False)
        self.assertEqual(p.page(), 'activate')
        p.update_network(True, True)
        self.assertEqual(p.page(), 'test')
        p.tested = True
        self.assertEqual(p.page(), 'steam')
        p.source = True
        self.assertEqual(p.page(), 'prepare')
        p.prepared = True
        self.assertEqual(p.page(), 'ready')
        p.syncing = True
        self.assertEqual(p.page(), 'waiting')
        p.confirmed = True
        self.assertEqual(p.page(), 'launch')
        p.launched = True
        self.assertEqual(p.page(), 'playing')
        p.update_network(True, False)
        self.assertEqual(p.page(), 'lost')
        self.assertFalse(p.confirmed)
        p.ending = True
        p.update_network(True, True)
        self.assertEqual(p.page(), 'disconnect')
        p.update_network(True, False)
        self.assertEqual(p.page(), 'done')

    def test_prepare_first(self):
        p = Progress(offline=True, source=True)
        self.assertEqual(p.page(), 'prepare')
        p.prepared = True
        self.assertEqual(p.page(), 'prepared')
        p.offline = False
        self.assertEqual(p.page(), 'invite')
        p.invited = True
        p.update_network(True, True)
        self.assertEqual(p.page(), 'test')
        p.tested = True
        self.assertEqual(p.page(), 'ready')
        p.update_network(True, False)
        p.update_network(True, True)
        self.assertEqual(p.page(), 'test')

    def test_only_named_candidates(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'other.zip').touch()
            self.assertIsNone(invitation(root))
            for name in ('Dark-Messiah-Gast.zip', 'Dark-Messiah-Einladung.dmo'):
                (root / name).touch()
                self.assertEqual(invitation(root), root / name)

    def test_private_errors(self):
        for action in ('test', 'invite', 'prepare'):
            self.assertNotIn('secret', recovery(action, OSError('secret')))


class WizardTests(unittest.TestCase):
    def setUp(self):
        self.window = tk.Tk()
        self.addCleanup(self.window.destroy)
        with patch.object(app.Assistant, 'check_local'), patch.object(app.Assistant, 'network'):
            self.ui = app.Assistant(self.window)

    def test_pages_fit(self):
        ui = self.ui
        ui.source = Path('C:/' + 'a' * 120)
        ui.candidate = Path('Dark-Messiah-Einladung.dmo')
        for page in ('invite', 'install', 'activate', 'test', 'steam', 'prepare', 'prepared',
                     'ready', 'waiting', 'launch', 'playing', 'lost', 'disconnect', 'done',
                     'damaged', 'bad_access'):
            with self.subTest(page=page), patch.object(ui.s, 'page', return_value=page):
                ui.draw()
                self.window.update_idletasks()
                self.assertTrue(ui.status.winfo_ismapped())
                self.assertGreaterEqual(ui.text.winfo_height(), ui.text.winfo_reqheight())
                for b in ui.buttons.winfo_children():
                    self.assertTrue(b.winfo_ismapped())
                    self.assertGreaterEqual(b.winfo_width(), b.winfo_reqwidth())

    def test_unconfirmed_launch_blocked(self):
        ui = self.ui
        with patch.object(app.subprocess, 'Popen') as start, patch.object(ui, 'network'):
            ui.launch()
            start.assert_not_called()

    def test_stop_allows_shutdown(self):
        ui = self.ui
        ui.s.syncing = ui.s.active = ui.closing = True
        ui.stop_sync()
        ui.events.put(('stopped', None))
        with patch.object(ui, 'network'):
            ui.poll()
        self.assertFalse(ui.busy)
        self.assertEqual(ui.s.page(), 'disconnect')


if __name__ == '__main__':
    unittest.main()
