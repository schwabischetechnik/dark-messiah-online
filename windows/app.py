"""Dark Messiah Online · Windows guest assistant."""
import contextlib
import io
import os
from pathlib import Path
import queue
import socket
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox
import webbrowser

import guest
import duosync
import gastnetz

ROOT = Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'DarkMessiahOnlineData'
ACCESS = ROOT / 'Zugang'
GAME = ROOT / 'Partie/Spiel'
ASSETS = Path(__file__).parent
GOLD, PAPER, DARK, PANEL = '#edc383', '#fff1d7', '#0c1214', '#182225'


def steam_folder():
    if os.name == 'nt':
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Valve\Steam') as key:
                return Path(winreg.QueryValueEx(key, 'SteamPath')[0])
        except OSError:
            pass
    return Path(os.environ.get('ProgramFiles(x86)', '')) / 'Steam'


def assigned():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.bind((duosync.GUEST, 0))
        return True
    except OSError:
        return False


class Assistant:
    def __init__(self, window):
        self.w = window
        self.events = queue.Queue()
        self.stop = threading.Event()
        self.busy = False
        self.syncing = False
        self.buttons = []
        window.title('Dark Messiah Online · Gastassistent')
        window.configure(bg=DARK)
        window.resizable(False, False)
        if os.name == 'nt':
            window.iconbitmap(str(ASSETS / 'crest.ico'))
        self.banner = tk.PhotoImage(file=str(ASSETS / 'header.png'))
        tk.Label(window, image=self.banner, bd=0).pack(fill='x')
        panel = tk.Frame(window, bg=DARK, padx=20, pady=10)
        panel.pack(fill='both', expand=True)
        self.state = tk.StringVar()
        tk.Label(panel, textvariable=self.state, fg=GOLD, bg=DARK, font=('Segoe UI', 10)).pack(anchor='w')
        for title, items in [
                ('01   VERBINDUNG', [('Einladung öffnen', self.invite), ('WireGuard öffnen', self.wireguard),
                                    ('Netz testen', self.nettest)]),
                ('02   SPIELKOPIE', [('Steam prüfen', self.detect), ('Ordner wählen', self.choose),
                                   ('Mods einrichten', self.prepare)]),
                ('03   PARTIE', [('Abgleich starten', self.sync), ('Spiel starten', self.launch),
                               ('Archiv öffnen', self.archive)])]:
            tk.Label(panel, text=title, bg=DARK, fg=PAPER, pady=6,
                     font=('Segoe UI', 10, 'bold')).pack(anchor='w')
            row = tk.Frame(panel, bg=DARK)
            row.pack(fill='x')
            for label, fn in items:
                b = tk.Button(row, text=label, command=fn, bg=PANEL, fg=GOLD,
                              activebackground=GOLD, activeforeground=DARK, bd=0, padx=4,
                              pady=5, font=('Segoe UI', 10), width=20, cursor='hand2')
                b.pack(side='left', padx=2, expand=True, fill='x')
                self.buttons.append(b)
        self.log = tk.Text(panel, bg='#070d0e', fg='#c5d5d0', wrap='word', height=5,
                           font=('Segoe UI', 10), width=70, padx=10, pady=6, bd=0, state='disabled')
        self.log.pack(fill='x', pady=(12, 4))
        tk.Button(panel, text='Anleitung und Hilfe ↗', bg=DARK, fg=GOLD, bd=0,
                  command=lambda: webbrowser.open('https://github.com/schwabischetechnik/'
                                                  'dark-messiah-online/blob/main/WINDOWS-GAST.md')).pack()
        self.source = None
        self.refresh()
        self.say('Zuerst Einladung öffnen, dann WireGuard aktivieren. Netztest nach Absprache. '
                 'Für den Netztest ist keine Spielkopie nötig.')
        self.detect()
        self.w.after(150, self.poll)
        self.w.protocol('WM_DELETE_WINDOW', self.close)

    def say(self, text):
        self.log.config(state='normal')
        if int(self.log.index('end-1c').split('.')[0]) > 200:
            self.log.delete('1.0', '51.0')
        self.log.insert('end', str(text).strip() + '\n')
        self.log.see('end')
        self.log.config(state='disabled')

    def refresh(self):
        self.state.set('Zugang ' + ('✓' if ACCESS.is_dir() else 'offen') + '     ·     Tunnel-IP ' +
                       ('✓' if assigned() else 'offen') + '     ·     Spielkopie ' +
                       ('✓' if GAME.is_dir() else 'offen'))
        for i, button in enumerate(self.buttons):
            disabled = self.busy and not (self.syncing and i >= 6)
            button.config(state='disabled' if disabled else 'normal')
        self.buttons[6].config(text='Abgleich stoppen' if self.syncing else 'Abgleich starten')

    def poll(self):
        while not self.events.empty():
            entry = self.events.get_nowait()
            if entry is None:
                self.busy = self.syncing = False
            else:
                self.say(entry)
        self.refresh()
        self.w.after(800, self.poll)

    def task(self, action, syncing=False):
        if self.busy:
            return
        self.stop.clear()
        self.busy, self.syncing = True, syncing
        self.refresh()

        def run():
            try:
                self.events.put(action())
            except Exception as error:
                self.events.put('Gestoppt · ' + str(error))
            finally:
                self.events.put(None)
        threading.Thread(target=run, daemon=True).start()

    def invite(self, path=None):
        path = path or filedialog.askopenfilename(filetypes=[('Einladung', '*.dmo *.zip')])
        if path and messagebox.askyesno('Zugang importieren', 'Nur die persönliche Einladung des Hosts '
                                         'verwenden. Zugangsdaten lokal für dieses Windows-Konto speichern?'):
            self.task(lambda: guest.invite(Path(path), ROOT))

    def copy(self, text):
        self.w.clipboard_clear()
        self.w.clipboard_append(str(text))

    def wireguard(self):
        exe = Path(os.environ.get('ProgramW6432', os.environ.get('ProgramFiles', 'C:/Program Files'))) / 'WireGuard/wireguard.exe'
        if not exe.is_file():
            self.say('WireGuard installieren und danach erneut auf „WireGuard öffnen“ klicken.')
            webbrowser.open('https://www.wireguard.com/install/')
            return
        if not ACCESS.is_dir():
            self.say('Erst die Gasteinladung öffnen.')
            return
        self.copy(ACCESS / 'dmgast.conf')
        self.say('Profilpfad kopiert. In WireGuard „Tunnel aus Datei importieren“, Strg+V, Enter. '
                 'Falls dmgast schon vorhanden ist, nur aktivieren. Nach dem Spielen wieder deaktivieren.')
        try:
            os.startfile(str(exe))
        except OSError as error:
            self.say(error)

    def connected(self):
        if not ACCESS.is_dir() or not assigned():
            self.say('Einladung importieren und den Tunnel dmgast aktivieren.')
            return False
        return True

    def nettest(self):
        if self.connected():
            self.say('Prüfe UDP und die TLS-Testdatei. Der Host muss im Netztest warten.')
            def run():
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    gastnetz.test(ACCESS)
                return out.getvalue() + 'Netztest bestanden. Jetzt auf den Spielhost warten.'
            self.task(run)

    def detect(self):
        try:
            found = guest.discover(steam_folder())
            if found:
                self.source = found
                self.say('Steam-Spiel gefunden · ' + str(found))
            else:
                self.say('Steam-Spiel nicht erkannt. Bei Bedarf Ordner mit mm.exe auswählen.')
        except OSError as error:
            self.say(error)

    def choose(self):
        folder = filedialog.askdirectory(title='Einzelspieler-Ordner mit mm.exe')
        if folder:
            self.source = Path(folder) if guest.is_game(Path(folder)) else None
            self.say(self.source or 'Kein passender Spielordner.')

    def prepare(self):
        if not self.source:
            self.choose()
        if not self.source:
            return
        if messagebox.askyesno('Sicherung und Mods', 'Spiel und Launcher schließen. Von GitHub die drei '
                               'wiltOS-Pakete (Launcher, Advanced SDK und Co-op) herunterladen und prüfen? '
                               'Sicherung und Spielkopie benötigen etwa zweimal die Spielgröße. '
                               'Die Steam-Installation bleibt unverändert. Ziel:\n' + str(ROOT)):
            self.task(lambda: guest.prepare(self.source, ROOT, self.events.put))

    def sync(self):
        if self.syncing:
            self.stop.set()
            self.say('Abgleich endet nach dem laufenden Abruf.')
            return
        if not self.connected():
            return

        def run():
            confirmed = False
            while not self.stop.is_set():
                try:
                    with contextlib.redirect_stdout(io.StringIO()) as out:
                        duosync.pull(ACCESS, True)
                    if out.getvalue():
                        self.events.put(out.getvalue())
                    elif not confirmed:
                        self.events.put('Spielhost erreichbar. Archiv abgeglichen.')
                    confirmed = True
                except duosync.ERRORS as error:
                    confirmed = False
                    self.events.put('Abgleich ausstehend · ' + str(error))
                self.stop.wait(5)
            return 'Abgleich beendet.'
        self.say('Abgleich aktiv. Alle fehlenden Versionen dieses Teams werden abgerufen.')
        self.task(run, True)

    def launch(self):
        if not self.connected():
            return
        try:
            guest.check_mods(GAME)
            if not messagebox.askokcancel('Experimenteller Spielstart',
                    'Steam muss angemeldet sein. Mod-Launcher der Kopie starten? '
                    'Advanced SDK vor Co-op prüfen und „Launch with Mods“ wählen. '
                    'Bei Wechsel zur Originalinstallation abbrechen. '
                    'Der Beitrittsbefehl wird in die Zwischenablage kopiert.'):
                return
            self.copy('connect 10.77.42.2:27015')
            subprocess.Popen([str(GAME / 'mm.exe')], cwd=GAME)
            self.say('In der Spielkonsole einfügen: connect 10.77.42.2:27015')
        except Exception as error:
            self.say('Spielstart gestoppt · ' + str(error))

    def archive(self):
        if ACCESS.is_dir():
            folder = ACCESS / 'staende'
            folder.mkdir(exist_ok=True)
            os.startfile(str(folder))
        else:
            self.say('Noch kein Zugang vorhanden.')

    def close(self):
        if self.busy:
            self.stop.set()
            self.say('Bitte warten, bis der laufende Vorgang beendet ist.')
        else:
            self.w.destroy()


if __name__ == '__main__':
    window = tk.Tk()
    app = Assistant(window)
    if len(sys.argv) == 2 and sys.argv[1] == '--smoke':
        window.update()
        window.destroy()
    elif len(sys.argv) == 2 and sys.argv[1].lower().endswith('.dmo'):
        window.after(300, lambda: app.invite(sys.argv[1]))
    if sys.argv[1:] != ["--smoke"]:
        window.mainloop()
