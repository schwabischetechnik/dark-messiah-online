# Dark Messiah Online – Speicherprobe im LAN

Die vorbereitete Testkopie liegt in `privat/duo` und hat ein eigenes Proton-Profil in `privat/proton`. Nur im vertrauten LAN testen. Die Kopie setzt sv_lan und entfernt die zusätzliche Masterserver-Adresse aus der Mod-Konfiguration. Eine wirksame Netzisolierung ist damit nicht nachgewiesen. Den Teststand `duo_test` kann ein erneutes Sichern überschreiben.

## Vorbereitung

Für den Gast zunächst im eigenen Netz die Ausstattung abfragen. Der Python-Code wird über Standardeingabe ausgeführt und legt auf dem Ziel keine Projektdateien an.

```bash
python3 -B werkzeuge/gastcheck.py
ssh -T -o BatchMode=yes -o StrictHostKeyChecking=yes -o UpdateHostKeys=no gast-rechner python3 -B - < werkzeuge/gastcheck.py
```

Der Bericht prüft die Linux-Standardpfade des Launchers, Grafikgeräte, X-Sockets, Werkzeuge, freien Platz und Debian-Vulkan-Loader. Andere Steam-Bibliotheken können fehlen. Ein leeres DISPLAY bei SSH sagt wenig über die lokale Sitzung. Die Testkopie auf dem L15 belegt rund 7 GiB zusätzlich zur Installation, das Profil rund 383 MiB. Vor dem Duo-Test den zweiten spielbereiten Zugang klären.

### Ohne Monitor

Nach Freigabe für kurze GPU-Nutzung lassen sich diese beiden Tests vom Projektordner aus ohne Installation auf dem Gast ausführen. Sie benötigen Python 3 und die bereits vorhandenen Grafikbibliotheken. Der Rechnername ist ein lokaler SSH-Alias.

```bash
ssh -T -o BatchMode=yes -o StrictHostKeyChecking=yes -o UpdateHostKeys=no gast-rechner timeout 15 python3 -B - < werkzeuge/grafikprobe.py
ssh -T -o BatchMode=yes -o StrictHostKeyChecking=yes -o UpdateHostKeys=no gast-rechner timeout 15 python3 -B - < werkzeuge/vulkanprobe.py
```

In der Ausgabe den **Gerätenamen** kontrollieren. Auch ein alleiniger Erfolg mit llvmpipe ergibt Rückgabewert 0. Für die GTX 1080 Ti wurden sowohl der RGB-Pixelvergleich über EGL als auch eine Vulkan-Grafikwarteschlange bestätigt. Beide Proben laufen ohne Fenster. Welche Grafik Proton in einer eigenen Sitzung tatsächlich nutzt, bleibt offen.

Auf einem bereits eingerichteten, freigegebenen Linux-Rechner im Projektordner ausführen. Beide Tests brauchen Xvfb, xvfb-run und xauth. Sie verwenden eine eigene Anzeige ohne TCP-Zugriff.

- `bash werkzeuge/bildschirmtest.sh` prüft 30 Bilder mit vkcube und die sechs GTK-Masken. Die ausgegebene GPU prüfen. Bei llvmpipe rechnet die CPU. Das sagt nichts über die Bildrate des Spiels aus.
- `bash werkzeuge/modfenstertest.sh` benötigt zusätzlich bubblewrap, freigegebene Benutzernamensräume, xdotool, die Testkopie und ein eingerichtetes Proton Experimental mit dist.lock. Es kopiert das Profil in einen temporären Speicher, isoliert Netz und Prozesse und bindet das Dateisystem schreibgeschützt ein. Eine temporäre Datei ersetzt die Proton-Sperre im Test. Nach Erkennung des Fenstertitels endet die Sitzung. Meldungen über die geschlossene X-Verbindung sind dabei zu erwarten. Der Test klickt nichts an.

Für den echten Gast muss danach in einer separaten Sitzung die Spielgrafik mit funktionierendem Treiber geprüft werden. Der isolierte Fenstertest hat absichtlich keine LAN-Verbindung. Keine Fernwartungsports öffnen.

### Paralleltest mit einer Installation

`bash werkzeuge/modfenstertest.sh --paar` startet zwei isolierte Mod-Launcher auf demselben Linux-Rechner. Die Testkopie wird gemeinsam schreibgeschützt gelesen. Jedes Fenster erhält eine eigene temporäre Profilkopie, eine virtuelle Anzeige und eigene Prozess- und Netzwerkbereiche. Der Test prüft die Fenstertitel im Sekundentakt für jeweils 15 Sekunden, verlangt unterschiedliche PID-Namensräume und berechnet die zeitliche Überschneidung. Kein Klick auf Spielstart, keine Anmeldung und keine Verbindung zwischen den Fenstern.

### Einzelstart mit Mods

Auf dem L15 im Projektordner ausführen. Zusätzlich zum Mod-Fenstertest werden Bubblewrap mit temporärem Overlay, ImageMagick (`import`), Python 3 mit Pillow, `dbus-run-session` und für die Laufzeitvarianten SteamLinuxRuntime_4 benötigt. Bei temporär entpacktem Xvfb zuerst Paketprüfsumme mit APT und die Programme mit dem Paket vergleichen. Danach dessen usr/bin für den Aufruf im PATH voranstellen.

```bash
bash werkzeuge/spielstarttest.sh bild
bash werkzeuge/spielstarttest.sh vergleich
```

`bild` öffnet nur den Mod-Launcher und speichert das Fensterbild. `vergleich` führt fünf Einzelversuche nacheinander aus. Jede Variante lässt sich auch einzeln als Argument verwenden.

| Variante | Vergleich mit | Änderung |
| --- | --- | --- |
| basis | duo-start.sh | unveränderter Aufruf |
| steam | basis | zusätzlich -steam für mm.exe |
| warten | basis | Proton waitforexitandrun |
| runtime | warten | SteamLinuxRuntime_4 vor Proton |
| runtime-steam | runtime | zusätzlich -steam für mm.exe |

Jeder Lauf hat ein eigenes Xvfb, einen privaten D-Bus und getrennte Prozess-, IPC- und Netzwerkbereiche. Der Originalordner und die Steam-Befehlspipe sind verdeckt. Spieländerungen landen in einem flüchtigen Overlay, das Proton-Profil und gegebenenfalls die Steam-Laufzeit in temporären Kopien. Der Test startet keinen Steam-Client und bildet keinen Start aus der Steam-Bibliothek nach.

Vor dem einzigen Klick prüft der Test Fenstertitel, 800×600 Pixel, die Bildausschnitte der aktiven Mods und der Schaltfläche „Launch with Mods“, den Prozesspfad, das Arbeitsverzeichnis, WINEPREFIX und das Fenster unter dem Mauszeiger. Bei anderer Schrift oder geänderter Oberfläche zuerst `start.png` prüfen. Der Test bedient keine Folgedialoge.

Pro Lauf bleiben `start.log` und Bilder unter `privat/startprobe.XXXXXXXX/`. Das Log enthält den tatsächlichen Startbefehl und die in mm.exe eingeblendeten Dateien der Kopie. Der bekannte Fehler wird über Fenstertitel und Bildausschnitt erkannt. Fehler und ungeklärter Spielstart liefern einen Rückgabewert ungleich null. Auch ein neues Fenster belegt keine Karte. Vor einem echten Spielnachweis Konsolenausgabe, Karte, sv_lan, status und Spielerlimit prüfen.

### Steam-Startkette prüfen

```bash
python3 -B werkzeuge/steamweg.py pruefen
DM_XBIN=/tmp/dm-display.XXXXXXXX/usr/bin /usr/bin/python3 -B werkzeuge/steamweg.py nachstellen
```

Der erste Aufruf vergleicht den letzten vollständig protokollierten Start für 2100 in Steams gameprocess_log.txt mit der erwarteten Argumentliste. Er startet keine Programme aus dem Protokoll. Der zweite Aufruf verlangt denselben Abgleich und führt anschließend die gesonderte Variante `kette` aus. Bei installiertem Xvfb entfällt DM_XBIN. Der temporäre Pfad ist ein Beispiel vom L15. Für diesen Ersatz prüft das Werkzeug beide Programme anhand der SHA-256-Werte aus dem geprüften Debian-Paket 2:21.1.16-1.3+deb13u4 für amd64.

Die Variante nutzt die installierten steam-launch-wrapper und reaper, eine temporäre Kopie von SteamLinuxRuntime_4 und Proton Experimental mit waitforexitandrun. An mm.exe geht wie im Protokoll nur -steam. Die Mod fügt eigene Parameter hinzu. Neben dem Original sind compatdata/2100 und shadercache/2100 durch leere Einhängungen verdeckt. Spiel, Profil und Shadercache liegen unter /tmp/probe/privat in der abgeschotteten Sitzung. Vor dem Start werden diese Einhängungen und die Versionen geprüft.

`steamweg.py probe STARTKETTE` ist der getestete Argumenteingang für eine spätere Integration. Er akzeptiert nur App-ID 2100 und die bekannte vollständige Argumentliste oder deren Teil ab SteamLinuxRuntime_4. Die eingehenden Argumente werden ausschließlich verglichen. Auch bei Übereinstimmung startet nur die isolierte Probe mit einer neu aufgebauten Umgebung. Das Werkzeug hat keinen Rückfall auf die empfangene Kommandozeile.

**Grenze der Probe** — Der Steam-Client selbst läuft außerhalb der Isolation. Die Startoptionen der Bibliothek bleiben unangetastet. Vor einem Bibliotheksstart muss auch der äußere Client von Original, bestehendem Profil und Spielständen getrennt sein. Eine Startoption greift erst beim Aufruf des Hilfsprogramms. Sie schützt nicht vor vorangehenden Updates oder Synchronisation. Die Variante `kette` bleibt getrennt vom Fünfervergleich.

Für die Partie zwei PCs im selben LAN mit jeweils eigener spielbarer Installation, Advanced SDK R2-03.23 und Co-op A2-03.23 vorsehen. Der Host verwendet die vorbereitete Testkopie. Ob der Gast mit unveränderter Co-op-Installation beitreten kann, ist Teil des Tests. Die alten Befehle `exec duo_sichern` und `exec duo_laden` verwenden den festen Namen `duo_test`. Für neue Versuche nur die unten erzeugten individuellen Befehle verwenden.

## Im Spiel

1. Auf dem Host im Projektordner `./dark-messiah-online` starten. Unter **Einrichtung** die Testkopie prüfen und unter **Verbindung** das LAN wählen. **Neue Kampagne → Spiel starten → Mod-Launcher öffnen** wählen. Die experimentelle Befehlsübergabe beim ersten Versuch ausgeschaltet lassen. Im wiltOS-Launcher Advanced SDK vor Dark Messiah Co-op laden. Im Spiel prüfen, dass die Konsole verfügbar ist und `sv_lan` den Wert 1 hat. Nur die Kopie benutzen. Falls Steam zum Original wechselt, abbrechen.
2. Als Host eine LAN-Karte starten und die Karte notieren. Der Vorschlag `map l00` ist noch ungeprüft. Der Gast wählt im eigenen Launcher **Beitreten**, gibt die LAN-Adresse des Hosts ein und nutzt nach dem Spielstart den angezeigten Konsolenbefehl. Bei einer unveränderten Co-op-Installation kann er direkt in der Spielkonsole `connect HOST-IP:27015` mit der tatsächlichen LAN-Adresse verwenden. Mit `status` zwei verbundene Spieler und zwei Plätze bestätigen. Beide nehmen unterschiedliche Gegenstände auf und stellen sich an verschiedene markante Orte. Positionen, Inventar, Fähigkeiten und einen Weltzustand festhalten. `exec duo_status` im Hostfenster protokolliert zusätzliche Informationen.
3. Auf dem Host in einem Terminal `python3 -B werkzeuge/duoprobe.py neu` aufrufen. Die Ausgabe nennt eine Laufkennung, einen einmaligen Speicherbefehl und den Pfad zur privaten Datei `beobachtung.json`. Dort unter `vorher` die Karte in Kleinbuchstaben, den Weltzustand und die Daten beider Figuren eintragen. Markante Weltmerkmale wie eine geöffnete Tür, eine erledigte Aufgabe und einen verschwundenen Gegenstand wählen. In den folgenden Befehlen LAUF durch die ausgegebene Kennung einschließlich duo_ ersetzen.
4. `python3 -B werkzeuge/duoprobe.py pruefen LAUF --warten 120` starten. Dann innerhalb von zwei Minuten den ausgegebenen `save`-Befehl genau einmal in der Hostkonsole eingeben. Alternativ nach dem Speichern ohne Warteoption prüfen. Bei Fehlern vor dem Beenden die Konsole sichern. Für einen neuen Speicherversuch eine neue Kennung anlegen.
5. Nur nach erfolgreicher Prüfung beide Spiele vollständig schließen. Beide neu starten, in der gleichen Rollenverteilung gemeinsam in die Lobby gehen. `python3 -B werkzeuge/duoprobe.py laden LAUF` prüft Datei und Sicherung erneut. Den ausgegebenen `load`-Befehl in der Hostkonsole verwenden. Bei Trennung erneut beitreten und Zeitpunkt und Folgen notieren.
6. Mit `status`, `exec duo_status` und beiden Spielansichten vergleichen. Unter `nachher` die beobachteten Werte in derselben Schreibweise eintragen. Die fünf Bestätigungen in der JSON-Datei je nach Befund von `null` auf `true` oder `false` setzen. Ungeklärtes leer bzw. auf `null` lassen. `python3 -B werkzeuge/duoprobe.py vergleich LAUF` nennt Unterschiede und Lücken. Rückgabewert 0 bedeutet vollständige übereinstimmende Angaben. Der Vergleich wertet Texte aus und kann weder den Neustart selbst erkennen noch die vollständige Spielwelt beweisen.

Die Probe beobachtet ausschließlich `privat/duo/mm/SAVE`. Sie verlangt eine neue, eindeutige Datei, zwei im Sekundenabstand identische Lesungen und getrennte Tabelleneinträge für Slot 1 und 2. Die Sicherung landet im Launcher-Archiv, der Bericht mit SHA-256, Karte, Größen und Positionen der Datenblöcke in `privat/proben/LAUF/datei.json`. Das Feld `spieltest` bleibt dort offen. Fehlt die Datei, mit `find privat/duo -iname 'LAUF.sav'` den tatsächlichen Speicherort prüfen. Keine alte Datei umbenennen.

## Wiederholbare Tests ohne laufendes Spiel

```bash
uv run werkzeuge/speichertest.py
uv run werkzeuge/ladetest.py
python3 werkzeuge/spielstand.py ~/.steam/debian-installation/steamapps/common/Dark*/mm/SAVE/*.sav
```

Die ersten beiden Programme führen x86-Code in Unicorn mit simulierten Schnittstellen aus. Sie brauchen die geprüften lokalen Versionen. Der Ladetest verwendet die Metadaten von mm-001.sav. Die Programme verändern keine Spielstände.

Mit `uv run werkzeuge/ladetest.py --stand privat/duo/mm/SAVE/LAUF.sav` kann eine spätere Duo-Datei die Tabellendaten für beide Plätze liefern. LAUF ersetzen. Pro Modul laufen zehn Fälle. Auch mit echter Datei bleiben Spielererzeugung, Handles und das Einlesen der eigentlichen Figuren simuliert.

**Vor dem Laden** in der Lobby mit `status` beide Spieler und zwei erlaubte Plätze kontrollieren. Im Emulator wird ein erst beim Lesen der Objektdaten verfügbarer Gastplatz in diesem Ladevorgang nicht erneut für den Spieleraufbau berücksichtigt. Bei einem Limit von eins gelangt der zweite Eintrag in die allgemeine Objekterzeugung. Wie das Spiel diesen Aufruf behandelt, ist offen. Bei Gastverlust den Status unmittelbar vor dem Laden, nach dem Kartenaufbau und nach einem erneuten Beitritt getrennt festhalten.

Mit `python3 -B -m unittest discover -s werkzeuge -p 'test_*.py'` laufen die Launcher- und Probenprüfungen in temporären Ordnern. Die synthetischen Dateien enthalten keine spielbare Welt.

## Neue Kopie bei leerem Ziel

Die lokale Testkopie und das Proton-Profil sind bereits eingerichtet. Fehlt eines davon, bei geschlossenem Spiel **Einrichtung** öffnen und den Platzbedarf vor dem Erstellen prüfen. Alternativ zeigt `python3 werkzeuge/launcher.py einrichten` die geplanten Ziele. Erst `python3 werkzeuge/launcher.py einrichten --ausfuehren` erstellt fehlende Ordner. Bestehende Ordner bleiben erhalten.

Für die Fehlersuche öffnet `bash werkzeuge/duo-start.sh` den Mod-Launcher direkt. Dieser Weg überspringt die grafische Vorprüfung und die Sicherung beim Fortsetzen.

## Ergebnis für das Logbuch

- Datum, Karte, Betriebssysteme, verwendete Mod-Versionen und Host
- Beide Spieler vor dem Speichern laut `status`, erkennbare Unterschiede zwischen den Figuren und Zustand der Welt
- Neue Datei, Änderungszeit, Ausgabe von `spielstand.py --duo` und etwaige Konsolenfehler
- Nach Neustart und Laden jeweils Zustand des Hosts und Gasts, Weltzustand, Trennung oder erneuter Beitritt
- Bestanden, fehlgeschlagen oder offen, mit erster beobachteter Abweichung

Fehlt die Datei oder Slot 2, zuerst das Schreiben untersuchen. Stehen beide Plätze in der Datei und der Gast verliert seine Figur, zuerst die verfügbaren Plätze beim Laden und die Zuordnung beim Wiederbeitritt prüfen. Die Tabelle allein belegt keine vollständige Wiederherstellung.
