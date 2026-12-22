"""Navigation independent of GUI, network and secrets."""
from dataclasses import dataclass
from pathlib import Path
import ssl
import zipfile


@dataclass
class Progress:
    invited: bool = False
    installed: bool = False
    active: bool = False
    tested: bool = False
    source: bool = False
    prepared: bool = False
    offline: bool = False
    syncing: bool = False
    confirmed: bool = False
    launched: bool = False
    ending: bool = False
    damaged: bool = False
    bad_access: bool = False

    def update_network(self, installed, active):
        self.installed, self.active = installed, active
        if not active:
            self.tested = self.confirmed = False

    def page(self):
        if self.ending:
            return 'disconnect' if self.active else 'done'
        if self.syncing:
            if not self.active:
                return 'lost'
            if self.launched:
                return 'playing'
            return 'launch' if self.confirmed else 'waiting'
        if self.offline:
            return self.game_page() if not self.prepared else 'prepared'
        if self.bad_access:
            return 'bad_access'
        if not self.invited:
            return 'invite'
        if not self.installed and not self.active:
            return 'install'
        if not self.active:
            return 'activate'
        if not self.tested:
            return 'test'
        if not self.prepared:
            return self.game_page()
        return 'ready'

    def game_page(self):
        if self.damaged:
            return 'damaged'
        return 'prepare' if self.source else 'steam'


def invitation(directory):
    if directory:
        for name in ('Dark-Messiah-Einladung.dmo', 'Dark-Messiah-Gast.zip'):
            candidate = Path(directory) / name
            if candidate.is_file() and not candidate.is_symlink():
                return candidate
    return None


def recovery(action, error):
    if isinstance(error, ssl.SSLError):
        return ('Zugang konnte nicht bestätigt werden. Windows-Uhrzeit prüfen und den Host '
                'fragen, ob ihr dieselbe gültige Einladung verwendet.')
    if action == 'invite':
        if isinstance(error, zipfile.BadZipFile):
            return 'Die Datei ist unvollständig. Lass dir die Originaleinladung erneut schicken.'
        return ('Einladung abgelehnt. Wähle die unveränderte .dmo oder das Gast-ZIP '
                'direkt vom Host. Vorhandene Zugänge bleiben erhalten.')
    if action == 'test':
        return ('Der Test war nicht erfolgreich. Bitte den Host, den Netztest erneut zu starten. '
                'Prüfe in WireGuard, ob „dmgast“ aktiv ist. Dann noch einmal testen.')
    if action == 'prepare':
        if isinstance(error, ValueError):
            return str(error) + ' Die Steam-Installation bleibt unverändert.'
        if isinstance(error, PermissionError):
            return 'Spiel und Launcher schließen. Prüfe, ob dein Konto Zugriff auf den Spielordner hat.'
        return ('Kopie nicht fertiggestellt. Internet, freien Speicher und Schreibrechte prüfen. '
                'Dann erneut versuchen. Das Original wurde nicht geändert.')
    return 'Vorgang fehlgeschlagen. Prüfe den letzten Schritt und versuche es erneut.'
