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
import guide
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


WG = Path(os.environ.get('ProgramW6432', os.environ.get('ProgramFiles', 'C:/Program Files'))) / 'WireGuard/wireguard.exe'
WG_URL = 'https://download.wireguard.com/windows-client/wireguard-installer.exe'
JOIN = 'connect 10.77.42.2:27015'
MUTED = '#bdc9c7'


class Assistant:
    def __init__(self, window, candidate=None):
        self.w = window
        self.s = guide.Progress()
        self.events = queue.Queue()
        self.stop = threading.Event()
        self.busy = ''
        self.source = None
        self.candidate = candidate
        self.notice = ''
        self.last_save = ''
        self.error = False
        self.downloading = False
        self.rendered = None
        self.closing = False
        window.title('Dark Messiah Online · Gastassistent')
        window.configure(bg=DARK)
        window.resizable(False, False)
        if os.name == 'nt':
            window.iconbitmap(str(ASSETS / 'crest.ico'))
        self.banner = tk.PhotoImage(file=str(ASSETS / 'header.png'))
        if window.winfo_screenheight() >= 680:
            tk.Label(window, image=self.banner, bd=0).pack()
        body = tk.Frame(window, width=660, height=426, bg=DARK)
        body.pack()
        body.pack_propagate(False)
        strip = tk.Frame(body, bg=DARK)
        strip.pack(fill='x', pady=(0, 16))
        self.steps = []
        for n, label in enumerate(('Einladung', 'WireGuard', 'Netztest', 'Spiel', 'Partie'), 1):
            item = tk.Label(strip, text=f'{n}   {label}', font=('Segoe UI', -13, 'bold'),
                            width=1, pady=10, bd=0)
            item.pack(side='left', fill='x', expand=True)
            self.steps.append(item)
        self.title = tk.Label(body, bg=DARK, fg=PAPER, font=('Georgia', -27), anchor='w')
        self.title.pack(fill='x', padx=26)
        self.text = tk.Label(body, wraplength=600, bg=DARK, fg='#e1e6e3', font=('Segoe UI', -16),
                             anchor='nw', justify='left')
        self.text.pack(fill='x', padx=27, pady=(10, 4))
        self.buttons = tk.Frame(body, bg=DARK)
        self.buttons.pack(side='bottom', fill='x', padx=24, pady=(0, 18))
        self.status = tk.Label(body, anchor='w', bg=PANEL, fg=GOLD, padx=13, pady=10,
                               wraplength=575, font=('Segoe UI', -14), justify='left')
        self.status.pack(side='bottom', fill='x', padx=26, pady=(4, 12))
        self.check_local()
        self.refresh()
        self.w.after(400, self.poll)
        self.w.protocol('WM_DELETE_WINDOW', self.close)

    def check_local(self):
        if ACCESS.exists():
            try:
                guest.profile((ACCESS / 'dmgast.conf').read_bytes())
                duosync.context(ACCESS, False)
                self.s.invited = True
            except Exception:
                self.s.bad_access = True
        if GAME.parent.exists():
            try:
                guest.check_mods(GAME)
                self.s.prepared = True
            except Exception:
                self.s.damaged = True
        self.detect()

    def detect(self):
        try:
            self.source = guest.discover(steam_folder())
        except OSError:
            self.source = None
        self.s.source = bool(self.source)

    def network(self):
        self.s.update_network(WG.is_file(), assigned())

    def tell(self, text='', error=False):
        self.notice, self.error = text, error
        self.draw()

    def refresh(self):
        old = self.s.page()
        self.network()
        if self.s.page() != old:
            self.notice, self.error = '', False
        self.draw()

    def content(self, page):
        game = ('Spiel vorbereiten', self.offline)
        wg = ('WireGuard öffnen', self.wireguard)
        end = ('Partie beenden', self.end)
        back = ('Zurück zur Verbindung', self.resume)
        archive = ('Archiv öffnen', self.archive)
        if page == 'invite':
            prompt = ('Die Einladung liegt neben dem Setup. Übernimm sie nur, wenn du sie direkt '
                      'von deinem Mitspieler erhalten hast.' if self.candidate else
                      'Dein Mitspieler schickt dir eine persönliche Datei. Speichere sie auf diesem PC. '
                      'Wähle die .dmo oder das Gast-ZIP direkt aus. Du musst nichts entpacken.')
            choices = [('Einladung auswählen', self.invite)]
            if self.candidate:
                choices.insert(0, ('Einladung übernehmen', lambda: self.invite(self.candidate)))
            return 1, 'Willkommen zur Zweierkampagne', prompt, (
                'Gefunden: ' + self.candidate.name if self.candidate else
                'Noch keine Einladung? Du kannst das Spiel schon vorbereiten.'), choices + [game]
        if page == 'bad_access':
            return 1, 'Zugang braucht deine Aufmerksamkeit', (
                'Der gespeicherte Zugang ist unvollständig. Schließe die App und sichere den '
                'Ordner „Zugang“. Benenne ihn dann um und öffne die App erneut, um die '
                'Originaleinladung zu importieren.'), 'Deine Sicherungen bleiben erhalten.', [
                    ('Datenordner öffnen', lambda: self.open_folder(ROOT))]
        if page == 'install':
            return 2, 'WireGuard installieren', (
                'WireGuard verbindet dich privat mit deinem Mitspieler. Klicke unten, öffne '
                '„wireguard-installer.exe“ im Browser-Download und bestätige die Installation. '
                'Lass dieses Fenster offen. Es geht automatisch weiter.'), (
                'Warte auf die Installation …' if self.downloading else 'Deine Einladung ist gespeichert.'), [
                ('Erneut herunterladen' if self.downloading else 'WireGuard herunterladen', self.download),
                ('Bereits installiert', self.locate_wg), game]
        if page == 'activate':
            return 2, 'Den Tunnel aktivieren', (
                '1. Öffne WireGuard über die Schaltfläche unten. Der Profilpfad wird kopiert.\n'
                '2. Wähle „Tunnel aus Datei importieren“, drücke Strg+V und Enter. '
                'Ist „dmgast“ schon vorhanden, überspringe den Import.\n'
                '3. Wähle „dmgast“ und klicke auf „Aktivieren“.'), (
                'Sobald die Tunneladresse erkannt wird, geht es automatisch weiter.'), [
                wg, ('Pfad kopieren', self.copy_profile), game]
        if page == 'test':
            return 3, 'Ist dein Mitspieler bereit?', (
                'Bitte deinen Mitspieler, den Netztest auf dem Host zu starten. '
                'Sobald er bereit ist, klicke innerhalb von zehn Minuten auf „Netz testen“. '
                'Das Spiel bleibt dabei geschlossen.'), (
                'Tunneladresse erkannt. Der Test prüft die Verbindung und eine Testdatei.'), [
                ('Netz testen', self.nettest), game, ('Host ist schon im Spiel', self.live)]
        if page == 'steam':
            return 4, 'Dein Spiel in Steam einrichten', (
                'Öffne Steam und installiere „Dark Messiah of Might and Magic Single Player“. '
                'Starte es einmal bis ins Hauptmenü und beende es. Klicke dann auf „Erneut suchen“. '
                'Alternativ wähle den Spielordner mit mm.exe.'), 'Das Einzelspielerspiel wurde noch nicht gefunden.', [
                ('Steam öffnen', self.steam), ('Erneut suchen', self.rescan),
                ('Ordner wählen', self.choose), back]
        if page == 'prepare':
            return 4, 'Sicherung und Spielkopie anlegen', (
                'Schließe das Spiel. Sichere wichtige Spielstände zusätzlich. Wir laden drei geprüfte '
                'wiltOS-Pakete von GitHub und richten die Mods in einer eigenen Kopie ein. '
                'Das Original bleibt unverändert. Halte etwa die doppelte Spielgröße auf C: frei.'), (
                'Gefunden: ' + str(self.source)[-96:]), [
                ('Kopie und Mods einrichten', self.prepare), ('Ordner wählen', self.choose), back]
        if page == 'prepared':
            return 4, 'Die Spielkopie ist bereit', (
                'Die Mods sind eingerichtet. Jetzt kannst du zur Verbindung zurückkehren oder '
                'das Fenster schließen und später über das Desktop-Symbol weitermachen.'), (
                'Du brauchst die Spielkopie nur einmal einzurichten.'), [back, ('Schließen', self.close)]
        if page == 'damaged':
            return 4, 'Spielkopie bitte prüfen', (
                'Eine vorhandene Kopie lässt sich nicht bestätigen. Schließe das Spiel und sichere '
                'deine Daten. Benenne den Ordner „Partie“ um und starte den Assistenten erneut. '
                'Er kann dann eine neue Kopie erstellen.'), 'Keine Dateien überschrieben.', [
                ('Datenordner öffnen', lambda: self.open_folder(ROOT)), back]
        if page == 'ready':
            return 5, 'Auf den Spielhost warten', (
                'Dein Mitspieler muss den Netztest beenden und die eigentliche Partie öffnen. '
                'Bleibe in Steam angemeldet. Sobald der Host bereit ist, starte den Abgleich. '
                'Du erhältst alle fehlenden gemeinsamen Spielstände.'), (
                'Der Abgleich läuft während der gesamten Partie.'), [
                ('Abgleich starten', self.sync), ('Netz erneut testen', self.resume), archive]
        if page == 'waiting':
            return 5, 'Verbindung zum Spielhost prüfen', (
                'Lass das Fenster geöffnet. Sobald dein Mitspieler die Partie mit '
                'Spielstandsicherung gestartet hat, wird die Verbindung bestätigt. '
                'Bei Abbrüchen versucht der Assistent es automatisch erneut.'), (
                'Warte auf die erste Bestätigung …'), [('Abgleich stoppen', self.stop_sync), wg]
        if page == 'lost':
            return 5, 'Tunnel unterbrochen', (
                'Aktiviere „dmgast“ wieder in WireGuard. Der Spielstandabgleich versucht '
                'automatisch, die Verbindung wiederherzustellen.'), 'Warte auf die Tunneladresse …', [wg, end]
        if page == 'launch':
            return 5, 'Bereit für den Spielstart', (
                'Melde dich in Steam an. Öffne mit „Spiel starten“ die Kopie. '
                'Prüfe im Mod-Fenster, dass Advanced SDK vor Co-op steht. '
                'Wähle „Launch with Mods“. Wenn Steam zum Original wechselt, brich ab.'), (
                'Spielhost bestätigt. Der Beitrittsbefehl wird beim Start kopiert.'), [
                ('Spiel starten', self.launch), archive, ('Abgleich stoppen', self.stop_sync)]
        if page == 'playing':
            return 5, 'Der Partie beitreten', (
                'Warte, bis dein Mitspieler auf der Karte ist. Öffne im Spiel die Entwicklerkonsole '
                '(meist ^ unter Esc), füge mit Strg+V den Befehl ein und drücke Enter.\n'
                + JOIN + '\nLass den Assistenten bis zum letzten Spielstand offen.'), (
                self.last_save or 'Abgleich aktiv. Warte vor dem Beenden auf den gemeinsamen Spielstand.'), [
                ('Befehl kopieren', self.copy_join), archive, ('Start erneut', self.retry_launch), end]
        if page == 'disconnect':
            return 5, 'Verbindung trennen', (
                'Der Abgleich ist beendet. Öffne WireGuard und klicke bei „dmgast“ auf '
                '„Deaktivieren“. Du kannst die Einladung für die nächste Partie behalten.'), (
                'Die gesicherten Versionen bleiben auf diesem PC.'), [wg, archive]
        return 5, 'Bis zur nächsten Partie', (
            'Öffne beim nächsten Mal Dark Messiah Online über das Desktop-Symbol. '
            'Der Assistent erkennt deinen Zugang und die Spielkopie wieder.'), (
            'Abgleich beendet. Tunneladresse nicht mehr aktiv.'), [('Schließen', self.close), archive]

    def draw(self):
        page = self.s.page()
        step, heading, body, hint, actions = self.content(page)
        if self.busy:
            actions = [('Bitte warten …', None)]
        stamp = (page, self.busy, heading, body, hint, tuple(a[0] for a in actions))
        self.status.config(text=self.notice or hint, fg='#ffad94' if self.error else GOLD)
        if stamp == self.rendered:
            return
        self.rendered = stamp
        for n, label in enumerate(self.steps, 1):
            label.configure(bg=GOLD if n == step else PANEL, fg=DARK if n == step else MUTED)
        self.title.configure(text=heading)
        self.text.configure(text=body)
        for child in self.buttons.winfo_children():
            child.destroy()
        for i, (name, action) in enumerate(actions):
            button = tk.Button(self.buttons, text=name, command=action, bd=0, pady=10,
                               padx=7, cursor='hand2', font=('Segoe UI', -13, 'bold'),
                               state='normal' if action else 'disabled', disabledforeground=DARK,
                               fg=PAPER if i else DARK, bg=PANEL if i else GOLD,
                               activebackground=PAPER, activeforeground=DARK)
            button.pack(side='left', padx=2, fill='x', expand=True)
            if not i and action:
                button.focus_set()

    def poll(self):
        while not self.events.empty():
            kind, value = self.events.get_nowait()
            if kind == 'notice':
                self.tell(value)
            elif kind == 'sync':
                self.s.confirmed = bool(value)
                if value and 'Gast gesichert' in value:
                    self.last_save = value.strip().splitlines()[-1]
                self.tell(self.last_save if value else
                          'Noch keine Bestätigung. Ist beim Host die Partie mit Abgleich gestartet?', not value)
            elif kind == 'stopped':
                self.busy = ""
                self.s.syncing = self.s.confirmed = self.s.launched = False
                self.s.ending = self.closing
                self.closing = False
                self.tell()
            else:
                self.busy = ''
                if kind == 'error':
                    self.tell(value, True)
                elif kind == 'invite':
                    self.s.invited = True
                    self.tell('Einladung gespeichert. Weiter mit WireGuard.')
                elif kind == 'test':
                    self.s.tested = True
                    self.tell('Netztest bestanden. Spielverkehr und Testdatei bestätigt.')
                elif kind == 'prepare':
                    self.s.prepared = True
                    self.tell(value)
        self.refresh()
        self.w.after(500, self.poll)

    def task(self, name, action, msg):
        if self.busy or self.s.syncing:
            return
        self.busy = name
        self.tell(msg)

        def run():
            try:
                self.events.put((name, action()))
            except Exception as error:
                self.events.put(('error', guide.recovery(name, error)))
        threading.Thread(target=run, daemon=True).start()

    def invite(self, path=None):
        path = path or filedialog.askopenfilename(filetypes=[('Einladung', '*.dmo *.zip')])
        if path and messagebox.askyesno('Einladung übernehmen',
                'Stammt diese Datei von deinem Mitspieler? Nur dann die persönlichen '
                'Zugangsdaten für dieses Windows-Konto speichern. Gib die Datei nie weiter.\n\n' + str(path)):
            self.task('invite', lambda: guest.invite(Path(path), ROOT), 'Prüfe deine Einladung …')

    def offline(self):
        self.s.offline = True
        self.tell()

    def resume(self):
        self.s.offline = self.s.tested = False
        self.tell()

    def live(self):
        if messagebox.askyesno('Ohne Netztest fortfahren?',
                'Ist der Netztest schon beendet und die echte Partie gestartet? '
                'Dann prüfen wir vor dem Spielstart den Abgleich direkt mit dem Host.'):
            self.s.tested = True
            self.tell()

    def copy(self, value):
        try:
            self.w.clipboard_clear()
            self.w.clipboard_append(str(value))
            return True
        except tk.TclError:
            self.tell('Kopieren fehlgeschlagen. Bitte erneut versuchen.', True)
            return False

    def copy_join(self):
        if self.copy(JOIN):
            self.tell('Befehl kopiert. In der Spielkonsole Strg+V und Enter drücken.')

    def copy_profile(self):
        if self.copy(ACCESS / 'dmgast.conf'):
            self.tell('Pfad kopiert. Im Dateifenster von WireGuard Strg+V und Enter drücken.')

    def download(self):
        self.downloading = True
        webbrowser.open(WG_URL)
        self.tell('Öffne wireguard-installer.exe in den Browser-Downloads. Danach geht es hier weiter.')

    def locate_wg(self):
        self.tell('Öffne WireGuard im Windows-Startmenü. Importiere „dmgast“ über den '
                  'kopierten Pfad und aktiviere den Tunnel.' if self.copy(ACCESS / 'dmgast.conf')
                  else 'Zwischenablage belegt. Bitte noch einmal versuchen.')

    def wireguard(self):
        if not self.s.ending:
            self.copy_profile()
        try:
            os.startfile(str(WG))
        except OSError:
            self.tell('Öffne WireGuard über das Windows-Startmenü und wähle „dmgast“.', True)

    def nettest(self):
        def run():
            with contextlib.redirect_stdout(io.StringIO()):
                gastnetz.test(ACCESS)
        self.task('test', run, 'Teste Spielverkehr und übertrage eine Testdatei. Bitte warten …')

    def steam(self):
        try:
            os.startfile('steam://nav/games')
        except OSError:
            webbrowser.open('https://store.steampowered.com/about/')
            self.tell('Installiere Steam und melde dich mit deinem eigenen Konto an.')

    def rescan(self):
        self.detect()
        self.tell('' if self.source else 'Kein Treffer. In Steam über „Verwalten → Lokale Dateien '
                  'durchsuchen“ den Ordner mit mm.exe suchen und unten auswählen.', not self.source)

    def choose(self):
        folder = filedialog.askdirectory(title='Einzelspieler-Ordner mit mm.exe')
        if folder:
            if guest.is_game(Path(folder)):
                self.source = Path(folder)
                self.s.source = True
                self.tell()
            else:
                self.tell('Das ist nicht der Einzelspieler-Ordner. Wähle den Ordner mit mm.exe, mm und bin.', True)

    def prepare(self):
        if messagebox.askokcancel('Sicherung und Mods', 'Ist das Spiel geschlossen? '
                'Mod Launcher, Advanced SDK und Co-op herunterladen und in der Kopie einrichten?'
                '\n\nQuelle: ' + str(self.source) + '\nZiel: ' + str(ROOT)):
            self.task('prepare', lambda: guest.prepare(self.source, ROOT,
                      lambda msg: self.events.put(('notice', msg))), 'Prüfe den Speicherplatz …')

    def sync(self):
        if self.s.syncing or not assigned():
            self.refresh()
            return
        self.stop.clear()
        self.s.syncing = True
        self.last_save = ''
        self.tell()

        def run():
            try:
                while not self.stop.is_set():
                    try:
                        with contextlib.redirect_stdout(io.StringIO()) as out:
                            duosync.pull(ACCESS, True)
                        self.events.put(('sync', out.getvalue() or 'ok'))
                    except duosync.ERRORS:
                        self.events.put(('sync', ''))
                    self.stop.wait(5)
            finally:
                self.events.put(('stopped', None))
        threading.Thread(target=run, daemon=True).start()

    def stop_sync(self):
        self.stop.set()
        self.busy = 'stopping'
        self.tell('Beende den laufenden Abruf …')

    def end(self):
        if messagebox.askyesno('Partie beenden',
                'Hast du den letzten Spielstand mit dem Host verglichen und das Spiel geschlossen? '
                'Dann kannst du den Abgleich jetzt stoppen.'):
            self.closing = True
            self.stop_sync()

    def retry_launch(self):
        self.s.launched = False
        self.tell()

    def launch(self):
        if not self.s.confirmed or not assigned():
            self.refresh()
            return
        try:
            guest.check_mods(GAME)
            self.copy(JOIN)
            subprocess.Popen([str(GAME / 'mm.exe')], cwd=GAME)
            self.s.launched = True
            self.tell()
        except Exception:
            self.tell('Spielstart fehlgeschlagen. Steam-Anmeldung und die Spielkopie prüfen. '
                      'Bei einem Wechsel zum Original bitte abbrechen.', True)

    def open_folder(self, path):
        try:
            path.mkdir(exist_ok=True)
            os.startfile(str(path))
        except OSError:
            self.tell('Ordner konnte nicht geöffnet werden. Prüfe deine Windows-Zugriffsrechte.', True)

    def archive(self):
        self.open_folder(ACCESS / 'staende')

    def close(self):
        if self.busy:
            messagebox.showinfo('Vorgang läuft', 'Bitte warte, bis der laufende Vorgang beendet ist.')
        elif self.s.syncing:
            self.end()
        elif self.s.active and not messagebox.askyesno('Tunnel noch aktiv',
                'WireGuard bleibt aktiv. Du kannst dmgast in WireGuard deaktivieren. Trotzdem schließen?'):
            return
        else:
            self.w.destroy()


if __name__ == '__main__':
    window = tk.Tk()
    args = sys.argv[1:]
    candidate = guide.invitation(args[1]) if len(args) == 2 and args[0] == '--from-setup' else None
    app = Assistant(window, candidate)
    if args == ['--smoke']:
        window.update()
        window.destroy()
    else:
        if len(args) == 1 and args[0].lower().endswith('.dmo') and not app.s.invited:
            window.after(300, lambda: app.invite(args[0]))
        window.mainloop()
