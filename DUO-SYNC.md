# Gemeinsame Spielstände auf beiden Rechnern

Der Host führt die Partie und schreibt die SAV. Der Gast bekommt eine vollständige Kopie jeder erkannten Duo-Version. Beide behalten ältere Versionen. Das Werkzeug führt keine Spielstände zusammen, löscht nichts und lädt keine Datei ins Spiel. Ein Tausch der Rollen ist für die zweite Stufe vorgesehen.

## Voraussetzungen

- Auf dem Linux-Host die Testkopie, Python ab 3.11 und OpenSSL 3. Die Duo-Probe prüft weiterhin den Spielzustand getrennt.
- Auf dem Windows-Gast Python ab 3.11 mit dem Befehl `py -3` und ein beschreibbarer lokaler Ordner mit Hardlinks, etwa auf NTFS.
- Auf beiden PCs der [private Tunnel](server/README.md) mit dem aktuellen Relay-Filter. Nur vom Gast 10.77.42.3 zum Host 10.77.42.2 wird zusätzlich TCP 27017 benötigt. Diesen Port nicht im Internet öffnen. Vorab das eigene Relay aktivieren. Vor dem Gastversuch den [Netztest](server/README.md#aktive-vm-und-echter-relaytest) durchführen.
- Eigene Steam-Zugänge und eigene Spielinstallationen für die Partie. Die Sicherung benötigt keine Steam-Anmeldung.

## Einmal pro Zweierteam

Für ein neues Team am Linux-Host im Projektordner ausführen.

```bash
python3 -B werkzeuge/duosync.py einrichten
```

Der Befehl erzeugt ausschließlich in einem neuen Ordner `privat/duosync` die Unterordner `host` und `gast`. Beide haben einen eigenen privaten Schlüssel, ein eigenes Zertifikat und das öffentliche Zertifikat des Partners. Die Zertifikate gelten 365 Tage. Nur den **Ordner gast** vertraulich und direkt an den Mitspieler übergeben. Er enthält dessen privaten Schlüssel, die Python-Dateien und start.cmd. Keine Schlüssel ins Repository oder an das Relay geben. Bei Verlust oder Ablauf beide Programme stoppen, den bisherigen Ordner samt Archiven privat aufbewahren und ein neues Paar einrichten. Für ein anderes Team keine alten Archive übernehmen.

## Im isolierten Steam-Client

Bei [partie](STEAM-TEST.md#internetpartie-mit-windows-gast) übernimmt der Host den Abgleich automatisch aus einem neuen Ordner unter privat/partie.*. Der Gast verwendet start.cmd. Die Archive sind dieselben wie unten. Hostmeldungen stehen im privaten start.log. Die folgende manuelle Anleitung gilt nur für die separate Testkopie.

## Während der Partie mit der separaten Testkopie

1. Beide verbinden sich mit dem Tunnel. Auf dem Host vor dem ersten Speichern `python3 -B werkzeuge/duosync.py host` ausführen und „Host bereit“ abwarten. Die Überwachung ist ein eigenes Terminalprogramm. Der grafische Launcher startet sie noch nicht.
2. Der Gast führt im entpackten Ordner `start.cmd` aus. Alternativ dort `py -3 -B duosync.py gast --einmal` für einen einzelnen Abgleich. Der Gast fragt im Dauerbetrieb alle fünf Sekunden erneut an.
3. Eine [Duo-Probe](DUO-TEST.md#im-spiel) durchführen. Die Überwachung liest alle neuen und geänderten SAV-Dateien in `privat/duo/mm/SAVE`, auch Autosaves. Beim Start bereits vorhandene Dateien bleiben ausgenommen, bis sie sich ändern. Nur gemeinsam bestimmte Partien spielen, solange die Überwachung läuft.
4. Vor dem Beenden für die gewünschte Version „Host gesichert“, „Gast gesichert“ und „Gast bestätigt“ mit gleichem Dateinamen prüfen. Der SHA-256-Wert im Namen muss zum Bericht der Duo-Probe passen. Mit Strg+C beenden. Ist der Gast offline, bleiben die Versionen auf dem Host für die nächste Verbindung erhalten. Bei verlorener Bestätigung beide Archivdateien vergleichen.
5. Die Dateien liegen auf dem Host in `privat/duosync/host/staende` und beim Gast in `staende` neben start.cmd. Für eine Wiederherstellung beim bisherigen Host eine unveränderte Version unter ihrem vollständigen Namen in `privat/sicherungen` kopieren, dabei nichts überschreiben. Im Launcher unter Spielstände die Sicherung unter neuem Namen wiederherstellen und die [Ladeprobe](DUO-TEST.md#im-spiel) beachten.

## Was die Prüfung aussagt

Der Host vergleicht zwei aufeinanderfolgende Lesungen im Abstand von mindestens einer Sekunde. Sehr kurzlebige Zwischenstände können entgehen. Das Limit beträgt 64 MiB pro SAV. Nur unterschiedliche Dateiinhalte mit den Spielerplätzen 1 und 2 werden archiviert. Die Dateinamen bestehen aus einem Zeitstempel des Hosts und SHA-256. Es gibt keine automatische Löschung. Freien Speicher auf beiden Rechnern im Blick behalten.

Der Gast fordert fehlende Versionen über TLS 1.3 mit gegenseitiger Zertifikatsprüfung an. Er prüft die vollständige SAV, liest die temporäre Datei zurück und veröffentlicht sie per Hardlink ohne Überschreiben. Pro Version bestätigt er die Prüfsumme. Ein Abbruch vor Abschluss hinterlässt keine unfertige SAV im Archiv. Bei beschädigter Datei oder abweichender Prüfsumme zum selben Zeitstempel stoppt der betreffende Abgleich. Beide Kopien erhalten, Ursache prüfen und die beschädigte Datei getrennt aufbewahren, bevor erneut abgeglichen wird.

Die Übertragung sichert die Bytes der SAV. Erst ein echter Neustart mit beiden Spielern zeigt, ob die Spielwelt und beide Figuren tatsächlich wiederhergestellt werden. Grafiken, Zugangsdaten, Mods und Beobachtungsprotokolle gehören nicht zur SAV. Der Windows-Test und der Versuch über zwei echte Internetanschlüsse stehen aus.
