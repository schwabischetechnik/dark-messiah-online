# Dark Messiah Online – Windows-Gastassistent

**[Windows-Setup herunterladen (x64)](https://github.com/schwabischetechnik/dark-messiah-online/releases/download/v0.3.0-alpha.1/Dark-Messiah-Online-Setup.exe)** · [Prüfsumme und Release-Hinweise](https://github.com/schwabischetechnik/dark-messiah-online/releases/tag/v0.3.0-alpha.1)

Die Alpha enthält Python. Du brauchst keine Kommandozeile und musst keine Mods von Hand kopieren. Der Netztest geht auch ohne Spiel. Das Setup ist noch nicht digital signiert. Nur aus diesem Repository beziehen, SHA-256 mit der Release-Datei vergleichen und bei Warnungen keine Schutzfunktionen abschalten.

## 1. Vor dem Termin

1. Installiere **Dark-Messiah-Online-Setup.exe** und öffne **Dark Messiah Online** über die Desktop-Verknüpfung.
2. Klicke **Einladung öffnen** und wähle die vertraulich erhaltene Datei **Dark-Messiah-Einladung.dmo**. Alternativ funktioniert das bisherige Gast-ZIP direkt ohne Entpacken. Die Datei enthält persönliche Schlüssel. Niemals weiterleiten oder hochladen.
3. Klicke **WireGuard öffnen**. Wenn WireGuard fehlt, öffnet sich die [offizielle Downloadseite](https://www.wireguard.com/install/). Installiere WireGuard für Windows und klicke im Assistenten erneut auf **WireGuard öffnen**.
4. Der Pfad zum Profil ist jetzt kopiert. In WireGuard **Tunnel aus Datei importieren** wählen, im Dateifeld **Strg+V** und **Enter** drücken. Falls der Tunnel **dmgast** bereits vorhanden ist, überspringe den Import. Noch nicht aktivieren.

## 2. Gemeinsamer Netztest

Wenn der Host bereit ist, **dmgast** aktivieren und im Assistenten **Netz testen** anklicken. Die Anzeige „Tunnel-IP ✓“ allein bestätigt noch keine Verbindung. Innerhalb des zehnminütigen Testfensters werden UDP 27015, die Sperre von 27016 und eine Testdatei über TCP 27017 geprüft. Warte auf **Netztest bestanden**. Kein Spiel und kein Abgleich während des Tests.

## 3. Spiel automatisch vorbereiten

Das kannst du auch schon vor dem Termin erledigen.

1. Mit deinem eigenen Steam-Konto **Dark Messiah of Might and Magic Single Player** installieren, einmal bis zum Hauptmenü starten und wieder schließen. Vorhandene Spielstände zusätzlich separat sichern.
2. **Steam prüfen** anklicken. Falls das Spiel fehlt, über **Ordner wählen** den Steam-Spielordner mit mm.exe auswählen.
3. **Mods einrichten** anklicken und den Download bestätigen. Die App prüft den Platzbedarf, lädt drei festgelegte Versionen von wiltOS über GitHub und prüft die Archive. Sie legt eine Sicherung und eine getrennte Spielkopie an. Halte auf dem Windows-Laufwerk etwa die doppelte Spielgröße plus 512 MiB frei. Warte auf **Sicherung und Spielkopie bereit**. Das Original wird nicht verändert.

## 4. Spielen und sichern

1. Sobald der Host vom Netztest zur Partie gewechselt hat, **Abgleich starten**. Alle fehlenden gemeinsamen Archivversionen werden abgerufen. Der Assistent bleibt offen.
2. In Steam angemeldet bleiben und **Spiel starten** anklicken. Im Mod-Launcher **Advanced SDK** vor **Co-op** kontrollieren und **Launch with Mods** wählen. Falls Steam zum Original wechselt, abbrechen.
3. Sobald die Karte beim Host läuft, in der Spielkonsole den kopierten Befehl `connect 10.77.42.2:27015` einfügen. Der Spielbeitritt ist experimentell.
4. Nach dem Speichern auf **Gast gesichert** warten und den Dateinamen mit dem Host vergleichen. **Archiv öffnen** zeigt die Kopien. Spiel beenden, **Abgleich stoppen**, dann **dmgast** in WireGuard deaktivieren.

**Deinstallation:** Über die Windows-Einstellungen entfernen. Die persönlichen Daten in `%LOCALAPPDATA%\DarkMessiahOnlineData` und das WireGuard-Profil bleiben erhalten. Den Ordner vertraulich behandeln. Vor dem Löschen Spielstände und Sicherung prüfen.

---

## Alternative für den manuellen Test ohne Installer

Die folgenden Schritte sind ausschließlich für das alte ZIP-Verfahren gedacht. Bei Nutzung des Assistenten hier aufhören. Niemals beide Varianten gleichzeitig starten.

Wir testen gemeinsam die Einzelspielerkampagne. **Für den ersten Netztest reichen die Schritte 1 bis 3 und 6.** Das Spiel und die Mods kannst du unabhängig davon vorbereiten. Ob der Beitritt und das spätere Laden mit beiden Figuren funktionieren, prüfen wir gemeinsam.

## Vor dem Termin

### 1. WireGuard installieren

- [ ] [WireGuard für Windows](https://www.wireguard.com/install/) herunterladen und installieren.
- [ ] WireGuard öffnen. Die Tunneldatei bekommst du separat von mir. Am Router musst du nichts einstellen.

### 2. Python prüfen

- [ ] Drücke **Windows + R**, gib `cmd` ein und drücke die Eingabetaste.
- [ ] Gib `py -3 --version` ein.
- [ ] Wenn Python 3.11 oder neuer angezeigt wird, bist du fertig. Andernfalls [Python für Windows](https://www.python.org/downloads/windows/) mit dem Befehl `py` installieren. Öffne danach ein neues Eingabefenster und wiederhole die Prüfung.

### 3. Dein persönliches Gastpaket einrichten

- [ ] Entpacke die separat erhaltene Datei `Dark-Messiah-Gast.zip` vollständig in einen eigenen lokalen Ordner, etwa `C:\DarkMessiahOnline`. Verwende einen beschreibbaren NTFS-Ordner außerhalb der Cloud-Synchronisation.
- [ ] Wähle in WireGuard **Tunnel aus Datei importieren** und öffne die entpackte Datei `dmgast.conf`.
- [ ] Lass den Tunnel **dmgast** bis zum gemeinsamen Test ausgeschaltet.

> Das ZIP enthält deine privaten Schlüssel. Bewahre es und den entpackten Ordner vertraulich auf. Schicke keine Schlüssel, Konfigurationsdateien, Steam-Passwörter oder Anmeldecodes weiter.

### 4. Spiel und Sicherung vorbereiten

- [ ] Installiere über deinen eigenen Steam-Account **Dark Messiah of Might and Magic Single Player**. Starte das Spiel bis ins Hauptmenü und beende es.
- [ ] Öffne in der Steam-Bibliothek per Rechtsklick auf das Spiel **Verwalten → Lokale Dateien durchsuchen**. Im richtigen Ordner liegt `mm.exe`.
- [ ] Kopiere vor der Mod-Installation den gesamten Spielordner inklusive vorhandener Spielstände als Sicherung an einen anderen Ort.

### 5. Mods abstimmen und installieren

Öffne die drei Links. Auf GitHub bekommst du die Dateien jeweils über **Code → Download ZIP**. Die Links führen zum aktuellen Stand. **Gleiche die Versionen vor dem Überschreiben mit mir ab.** Wenn eine Version unklar ist, warte mit der Installation bis zum Termin.

| Reihenfolge | Erweiterung | Unser Stand | Ziel im Spielordner |
|---|---|---|---|
| 1 | [wiltOS Mod Launcher](https://github.com/KingDavidW/DarkMessiah-ModLauncher-Files) | 11.03.2026 | direkt neben mm.exe |
| 2 | [Advanced SDK](https://github.com/KingDavidW/DarkMessiah-AdvancedSDK-Mod-Files) | R2-03.23 | `_mods\advanced_sdk` |
| 3 | [Dark Messiah Co-op](https://github.com/KingDavidW/DarkMessiah-Coop-Mod-Files) | A2-03.23 | `_mods\dm_coop` |

- [ ] Entpacke jedes ZIP separat. Kopiere jeweils den **Inhalt** des obersten GitHub-Ordners ins angegebene Ziel. Lege fehlende Zielordner an. Vermeide zusätzliche Unterordner wie `…-main`.
- [ ] Bestätige das Ersetzen der Launcher-Dateien erst nach Sicherung und Versionsabgleich.
- [ ] Starte den Einzelspieler über Steam. Aktiviere im Launcher zuerst **Advanced SDK**, danach **Dark Messiah Co-op**. Wähle **Launch with Mods**.
- [ ] Wenn du das Hauptmenü erreichst, beende das Spiel wieder. Bei einem Fehler schick mir den Meldungstext.

## Gemeinsam beim Termin

### 6. Verbindung testen

1. Lass das Spiel und `start.cmd` geschlossen. Warte, bis ich den Testhost gestartet habe.
2. Aktiviere **dmgast** in WireGuard.
3. Doppelklicke im entpackten Gastordner auf `netztest.cmd`. Wir haben zehn Minuten ab Hoststart.
4. Prüfe die Ausgabe. So sieht ein erfolgreicher Test aus:

```text
UDP 27015: 1200 Bytes bestätigt
UDP 27016: keine Antwort
TCP 27017: TLS und Prüfsumme OK. Testdatei wird entfernt.
```

**Keine Antwort auf 27016 ist richtig.** Bei einem Fehler reicht mir die Meldung aus dem Testfenster. Schließe das Fenster nach dem Test.

### 7. Der Partie beitreten

1. Lass WireGuard aktiv und warte, bis ich die Partie gestartet habe.
2. Starte im Gastordner `start.cmd` für die Spielstandsicherung. Lass das Fenster während der Partie offen.
3. Starte das Spiel mit beiden Mods wie in Schritt 5.
4. Öffne die Entwicklerkonsole im Spiel. Falls sie fehlt, sag mir Bescheid. Gib in der Spielkonsole folgenden Befehl ein:

```text
connect 10.77.42.2:27015
```

### 8. Spielstand prüfen und beenden

- [ ] Warte nach unserem Speichern auf **Gast gesichert**. Vergleiche mit mir den Dateinamen. Deine Kopien liegen im Ordner `staende` neben `start.cmd`. Das Laden prüfen wir separat.
- [ ] Beende das Spiel. Drücke im Fenster der Spielstandsicherung **Strg + C** und deaktiviere **dmgast** in WireGuard.
