# Launcher für die private Zweierkampagne

## Desktopfenster

Unter Linux im Anwendungsmenü **Dark Messiah Online** wählen oder im Projektordner `./dark-messiah-online` ausführen. Nach einem Umzug des Projektordners den eigenen Menüeintrag mit `bash werkzeuge/menue.sh` erneuern. Er verweist auf die lokale Installation. Das Spiel bleibt beim Öffnen des Fensters geschlossen.

- **Start und Partie** zeigen den letzten gemeinsamen Stand oder bieten eine neue Kampagne an. Beitreten fragt im LAN nach der privaten IPv4-Adresse des Hosts. Im Relay-Modus ist das Ziel fest. Die Rollenwahl gilt für die Partie. Einstellungen speichert die Startrolle dauerhaft.
- **Spielstände** trennt Testkopie, Steam-Einzelspielerstände und Sicherungen. Die kleinen Originalbilder aus den TGA-Dateien erscheinen, sofern vorhanden. Andernfalls dient die Burgillustration als Platzhalter. Sicherungen enthalten nur die SAV-Datei. Einzelstände lassen sich archivieren. Nur ein geprüfter gemeinsamer Stand kann als neue Datei wiederhergestellt werden.
- **Verbindung** speichert die Wahl LAN oder Relay beim Umschalten. Tunnel und Spielstart erfordern eine Bestätigung. Ein WireGuard-Handshake bestätigt keine Teilnahme am Spiel. Bei fehlenden Rechten bleibt er ungeprüft.
- **Einrichtung** zeigt die Versionsprüfung. Der Ordnerknopf öffnet die native Ordnerauswahl. Fehlende Voraussetzungen erscheinen im Prüfbericht. Eine bestehende Testkopie wird nicht überschrieben.
- **Einstellungen** speichert Rolle, bevorzugte Verbindung und LAN-Adresse. Zurücksetzen füllt das Formular mit Vorgaben. Erst Speichern übernimmt sie.

Das Fenster lässt sich am oberen Rand verschieben und unten rechts vergrößern. Escape schließt Dialoge oder führt zum Start. F5 prüft die lokalen Daten erneut, wenn keine ungespeicherten Änderungen vorliegen. Die Fensteroberfläche lädt Bilder aus `entwurf/bilder/`. Diese Originaldateien zusammen mit der Oberfläche behalten. Die [Galerie](entwurf/index.html) bleibt als Vergleich erhalten.

### Spiel starten

Unter Partie **Spiel starten** wählen. Die Zusammenfassung zeigt den Konsolenbefehl und startet nach Bestätigung den vorhandenen wiltOS-Launcher. Dort zuerst Advanced SDK und danach Co-op aktivieren. Der Befehl lässt sich im eigenen Fenster kopieren. Die automatische Übergabe bei neuer Kampagne und Beitritt ist experimentell und standardmäßig aus. Beim Fortsetzen erst mit beiden Spielern in die Lobby gehen und dann laden. Der [LAN-Test](DUO-TEST.md) steht noch aus.

### Technische Voraussetzungen und Prüfung

Die lokale Installation setzt Steam, Dark Messiah, Proton Experimental und die [geprüften Mods](PROJEKT.md#technische-grundlage) voraus. Das Spiel muss unter Proton bereits ein Profil für App-ID 2100 angelegt haben. Für den Menüeintrag wird zusätzlich `desktop-file-validate` benötigt. Die private Verbindung ist optional. Siehe [WireGuard](server/README.md).

Das Programm verwendet das System-Python mit PyGObject, GTK 3 und WebKitGTK 4.1. Die Oberfläche spricht über eine lokale Nachrichtenbrücke mit dem Python-Kern. Sie öffnet keinen HTTP-Port. Die HTML-Datei allein kann den Launcher nicht steuern. Die vorhandene Proton-Einrichtung wird weiterverwendet. Eine Windows-Version ist offen.

- `./dark-messiah-online --test` prüft die sechs Ansichten mit den lokalen Daten und schließt das Fenster selbstständig.
- `python3 -B werkzeuge/test_launcher.py` prüft den Kern mit temporären Daten.
- `OUT=/tmp/duo-ansichten node werkzeuge/fenstertest.cjs` benötigt Node mit Playwright und Chromium. Bei Bedarf die Pfade über NODE_PATH und BROWSER_PATH angeben. Der Test verwendet simulierte Befehle und schreibt nur Prüfbilder. Er startet keine Partie und ändert kein Netzwerkprofil.

## Kommandozeile

Die JSON-Schnittstelle bleibt zusätzlich zum Fenster nutzbar. Fehlermeldungen gehen an die Fehlerausgabe. In einer Vorschau zusätzlich das Feld `fehler` prüfen.

| Maske | Aufruf nach `python3 werkzeuge/launcher.py` | Ergebnis |
| --- | --- | --- |
| Start | `status` | Prüfungen, Vorgaben, Netz und letzter gemeinsamer Stand |
| Partie | `start menue`, `start neu`, `start beitreten`, `start fortsetzen --stand duo/duo_test.sav` | Vorschau mit Konsolenbefehl und möglichen Hindernissen |
| Spielstände | `staende`, `sichern duo/duo_test.sav`, `wiederherstellen archiv/DATEINAME.sav` | Bestandsliste, neue Sicherung oder Wiederherstellung unter neuem Namen |
| Verbindung | `verbindung`, `tunnel verbinden`, `tunnel trennen` | Status oder Vorschau des festen Systemdienstes |
| Einrichtung | `suchen`, `pruefen`, `einrichten` | Lokale Steam-Bibliotheken, Versionsprüfung und Platzbedarf für fehlende Komponenten |
| Einstellungen | `einstellungen`, `einstellungen --standard` | Einstellungen lesen oder auf Vorgaben zurücksetzen |

### Start und Einrichtung

Nur `start`, `einrichten` und `tunnel` benötigen zusätzlich `--ausfuehren` zum Ausführen. Einstellungen, Sicherung und Wiederherstellung schreiben sofort. Beispiel für den direkten Start des vorhandenen Mod-Launchers im Projektordner

```bash
python3 werkzeuge/launcher.py status
python3 werkzeuge/launcher.py start menue --ausfuehren
```

Im Launcher Advanced SDK und danach Co-op aktivieren. Vor dem Spielen kontrollieren, dass die Testkopie geöffnet wurde. Bei `neu` oder `beitreten` lässt sich mit `--automatisch` die Übergabe von Karte oder Ziel an den Mod-Launcher erproben. Ob der Mod-Launcher diese Parameter übernimmt und ob l00 für die Co-op-Kampagne geeignet ist, ist noch offen. Ohne diese Option den angezeigten Konsolenbefehl nach dem Start selbst verwenden. Ein gestarteter Prozess bestätigt keinen erfolgreichen Spielbeitritt. Bei `fortsetzen` wird vor dem Start eine Sicherung angelegt. Erst bei anwesendem Gast den ausgegebenen Ladebefehl verwenden. Siehe [LAN-Test](DUO-TEST.md).

Eine fehlende Testkopie wird bei `einrichten --ausfuehren` getrennt vom Original angelegt. Bei geschlossenem Spiel ausführen. Bestehende Ordner bleiben erhalten. Abweichende Versionen und fehlende Mods werden gemeldet. Eine automatische Beschaffung fremder Mods ist nicht enthalten. Die bereits verwendeten Quellen stehen im [Projektplan](PROJEKT.md).

### Lokale Daten

- `privat/launcher.json` enthält Rolle, Netz, Ziel im LAN und das Verzeichnis des Originalspiels. Beispiel für eine Änderung auf dem Gastrechner mit einer beispielhaften LAN-Adresse
  ```bash
  python3 werkzeuge/launcher.py einstellungen --rolle gast --netz lan --adresse 192.168.1.20
  ```
- Mit `einstellungen --spiel "/Pfad/zum/Spiel"` eine abweichende Installation wählen. Die automatische Suche nutzt gängige lokale Steam-Ordner und libraryfolders.vdf. Der Start setzt weiterhin die bisherige lokale Steam- und Proton-Umgebung voraus.
- `steam/` bezeichnet Originalstände, `duo/` Stände in der Testkopie, `archiv/` Sicherungen. Immer die vollständige ID aus der Liste verwenden. Es werden nur SAV-Dateien gesichert. Die Prüfung kontrolliert die Spielertabelle und beim Zurückholen zusätzlich die Prüfsumme. Sie kann keine Garantie für das Laden geben. Einzelspielerstände lassen sich archivieren, aber nicht als Duo-Stand zurückholen.
- `privat/start.log` enthält die lokale Ausgabe des Startskripts. Profile, Spielstände und Protokolle nicht weitergeben.

### Verbindung

Mit `einstellungen --netz relay --rolle host` oder `--rolle gast` den eigenen Zugang auswählen. Für `tunnel` muss ein Administrator das geprüfte, jeweilige Profil vorher unter /etc/wireguard für wg-quick bereitgestellt haben. Der Launcher steuert ausschließlich die Dienste wg-quick@dmhost oder wg-quick@dmgast. Das System entscheidet über die Berechtigung. Der Rechner sollte nur das eigene Profil erhalten. Es gibt keinen automatischen Import und keinen automatischen Verbindungsaufbau beim Start.

Die optionale Profilprüfung in `privat/zugang` liest die Adressfelder. Sie prüft keine geheimen Schlüssel. Eine fehlende lokale Datei ist bei einem separat eingerichteten Systemprofil normal. Route und letzter WireGuard-Handshake sind getrennte Befunde. Die Erreichbarkeit des eigentlichen Spielservers bleibt bis zum Spieltest ungeprüft. Siehe [Serveranleitung](server/README.md).

### Wenn etwas nicht funktioniert

| Beobachtung | Nächster Schritt |
| --- | --- |
| Das Fenster öffnet sich nicht | Im Projektordner `./dark-messiah-online` aus dem Terminal starten und die Fehlermeldung zu Python, GTK oder WebKit prüfen. |
| Der Start wird blockiert | In **Einrichtung** den Prüfbericht lesen und die erkannte Version mit dem Projektplan vergleichen. |
| Der Mod-Launcher öffnet sich, das Spiel fehlt | Die lokale Ausgabe in `privat/start.log` prüfen. |
| Fortsetzen fehlt | Unter **Spielstände → Kampagne** nach einem Stand mit beiden Spielerplätzen suchen. Die [LAN-Probe](DUO-TEST.md) beschreibt die Dateiprüfung. |
| Ein Tunnel ist aktiv, der Gast fehlt | Die Tunnelprüfung bestätigt keine Spielverbindung. Zieladresse, Port und Beitritt im Spiel getrennt prüfen. |
