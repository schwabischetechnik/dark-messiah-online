# Dark Messiah Online für Windows

**[Geführtes Setup für Windows x64 herunterladen](https://github.com/schwabischetechnik/dark-messiah-online/releases/download/v0.3.0-alpha.2/Dark-Messiah-Online-Setup.exe)** · [Prüfsumme und Versionshinweise](https://github.com/schwabischetechnik/dark-messiah-online/releases/tag/v0.3.0-alpha.2)

Speichere die persönliche **Dark-Messiah-Einladung.dmo** deines Mitspielers am besten neben der Setup-Datei. Starte das Setup und klicke zum Schluss auf **Fertigstellen**. Der Assistent führt dich durch die weiteren Schritte. Eine frühere Einladung oder ein vorhandener Zugang funktioniert weiterhin.

> Teile die Einladung mit niemandem. Sie enthält deine privaten Schlüssel. Das Setup ist eine unsignierte Testversion. Prüfe bei Bedarf die SHA-256-Prüfsumme und lass die Windows-Schutzfunktionen eingeschaltet.

[![Erste Seite im Gastassistenten mit Beispieleinladung](windows/welcome.png)](https://github.com/schwabischetechnik/dark-messiah-online/releases/tag/v0.3.0-alpha.2)

<details>
<summary>Fragen zur Einrichtung</summary>

**Kann ich schon vor dem Termin etwas tun?** Wähle im Assistenten „Spiel vorbereiten“. Du brauchst deine eigene Steam-Installation von Dark Messiah Single Player. Der Assistent kann das Spiel sichern, die Kopie anlegen und die drei Mods darin einrichten. Für den reinen Netztest brauchst du kein Spiel.

**Ich habe die alte Alpha installiert.** Schließe zuerst die App. Installiere das neue Setup mit demselben Windows-Konto. Die Daten bleiben getrennt vom Programm gespeichert. Du brauchst keine neue Einladung.

**WireGuard zeigt keine Verbindung.** Aktiviere „dmgast“ erst nach Absprache. Der Host startet den Netztest und du klickst auf „Netz testen“. Läuft schon die Spielpartie, nutze „Host ist schon im Spiel“. Nur der Host startet die Linux-Befehle.

**Wo sind meine Daten?** „Archiv öffnen“ zeigt die Spielstände. Die Deinstallation erhält die privaten Daten in `%LOCALAPPDATA%\DarkMessiahOnlineData` und das separat importierte WireGuard-Profil. Der Spielbeitritt und das gemeinsame Laden bleiben experimentell.

</details>

<details>
<summary>Altes ZIP-Verfahren ohne Assistenten (nur als Alternative)</summary>

Die folgenden Schritte sind ausschließlich für das alte ZIP-Verfahren gedacht. Niemals beide Varianten gleichzeitig starten.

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

</details>
