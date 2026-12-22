# Dark Messiah Online – Maskenentwurf 01

Diese sechs Bildvorlagen dienen der gemeinsamen Gestaltung. Angaben wie Stonehelm, Datum und Spielerzahl sind Beispiele. Sie dokumentieren den ursprünglichen Entwurf. Die umgesetzte Bedienung ist in der [Launcher-Anleitung](../LAUNCHER.md) beschrieben. Eine echte gemeinsame Partie ist noch nicht nachgewiesen.

## Gemeinsames Verhalten

Das Fenster hat links eine feste Navigation, rechts den Arbeitsbereich. Vorgesehen sind 1440 × 810 und eine kompakte Ansicht ab 1024 × 640. Bei wenig Platz weicht zuerst die Illustration. Die Texte bleiben lesbar und die Bedienfläche scrollt. Tab folgt der visuellen Reihenfolge. Enter löst die fokussierte Aktion aus, Escape schließt den aktuellen Dialog. Symbole erhalten Text, der Fokus einen hellen Rahmen. Status immer als Wort und Symbol zeigen.

Beim ersten Öffnen führt eine fehlende Voraussetzung zu Einrichtung. Später öffnet sich Start. Die Hostfolge ist Start → Partie → Spiel. Als Gast führt Beitreten zur Partie. Bei gestörter Verbindung führt der Rückweg aus Verbindung zur bisherigen Partie. Während einer Prüfung oder eines Starts bleibt dieselbe Aktion gesperrt. Rückfragen, Fehler, Fortschritt und der kopierbare Spielbefehl erscheinen direkt in der betroffenen Ansicht. Es sind keine zusätzlichen Fenster vorgesehen.

## 1. Start

Nach dem Öffnen die letzte gemeinsame Partie erkennen und mit einem Klick zur Vorbereitung wechseln.

**Bedienung**
Die letzte lesbare Duo-Datei der Testkopie mit Karte, Datum und den beiden Plätzen anzeigen. Fortsetzen öffnet die Partie mit diesem Stand. Neue Kampagne wählt einen frischen Start, ohne eine Datei zu überschreiben. Beitreten wechselt zur Gastrolle. Die Navigationsleiste führt zu allen sechs Ansichten.

**Sonderfälle**
Ohne Duo-Datei ist Neue Kampagne die Hauptaktion. Ein Einzelspielerstand bleibt im Archiv. Bei fehlender Installation direkt zur Einrichtung führen.

[Vorlage in voller Größe](bilder/01-start.png)

![Start](bilder/01-start.png)

## 2. Partie

Eine neue Kampagne vorbereiten, einen gemeinsamen Stand laden oder als Gast verbinden.

**Bedienung**
Host und Gast als exklusive Rollen wählen. Host wählt Neue Kampagne oder Fortsetzen und einen gültigen Duo-Stand. Gast sieht das Ziel und kann im LAN die Hostadresse eingeben. Im Tunnel ist die Zieladresse fest. Vor dem Start Rolle, Verbindung und gewählte Aktion zusammenfassen. Spiel starten öffnet die Testkopie. Der Übergang ins Spiel wird getrennt bestätigt.

**Sonderfälle**
Bei fehlender Route Verbindung öffnen. Unbekannte Anwesenheit als ungeprüft anzeigen. Solange die automatische Übergabe nicht belegt ist, den Konsolenbefehl zum Kopieren anbieten. Zurück behält die Auswahl.

[Vorlage in voller Größe](bilder/02-partie.png)

![Partie](bilder/02-partie.png)

## 3. Spielstände

Gemeinsame und einzelne Stände unterscheiden und eine frühere Fassung gefahrlos zurückholen.

**Bedienung**
Liste nach Änderungsdatum sortieren. Quelle, Dateiname, Karte, Zeit und Anzahl der Plätze zeigen. Für den gewählten Eintrag Details und passende Aktionen anbieten. Sichern schreibt eine neue, geprüfte Kopie. Wiederherstellen legt eine neue Datei unter eigenem Namen in der Testkopie an. Fortsetzen führt zur Hostrolle.

**Sonderfälle**
Kaputte Dateien mit Grund kennzeichnen. Einzelspielerdateien niemals zum gemeinsamen Fortsetzen vorschlagen. Leere Listen erklären. Bei Schreibfehlern bleibt die Quelle erhalten.

[Vorlage in voller Größe](bilder/03-spielstaende.png)

![Spielstände](bilder/03-spielstaende.png)

## 4. Verbindung

LAN oder den eigenen privaten Server wählen und die Ursache einer gestörten Verbindung eingrenzen.

**Bedienung**
LAN und privates Relay umschalten. Für das Relay Profil der gewählten Rolle prüfen. Nur Adressfamilie, Route und gegebenenfalls Zeitpunkt des letzten Handshakes anzeigen. Lokale Route, Antwort des Relays und Erreichbarkeit des Spielhosts getrennt ausweisen. Verbindung prüfen aktualisiert den Befund.

**Sonderfälle**
Fehlende Rechte ergeben Ungeprüft. Ein vorhandenes Profil allein bedeutet keine Verbindung. Bei Fehlern den betroffenen Schritt und den Weg zurück zum LAN anbieten. Keine privaten Schlüssel, Profilinhalte oder kompletten Adressen in der Diagnose.

[Vorlage in voller Größe](bilder/04-verbindung.png)

![Verbindung](bilder/04-verbindung.png)

## 5. Einrichtung

Vor dem ersten Start sicherstellen, dass Spiel, Mods und Testumgebung zusammenpassen.

**Bedienung**
Gefundene Steam-Installation bestätigen oder einen Ordner wählen. Komponenten, Versionen und Prüfstatus einzeln zeigen. Erneut prüfen aktualisiert die Liste. Testkopie erstellen erst nach Anzeige von Ziel und Speicherbedarf bestätigen lassen. Bestehende Kopie nie still ersetzen. Bei Erfolg zu Start wechseln.

**Sonderfälle**
Fehlende Dateien und abweichende Versionen unterscheiden. Für fehlende Mods auf die jeweilige Bezugsquelle verweisen. Wenn nur das Profil fehlt, ausschließlich das Profil vorbereiten. Keine Änderungen am installierten Spiel.

[Vorlage in voller Größe](bilder/05-einrichtung.png)

![Einrichtung](bilder/05-einrichtung.png)

## 6. Einstellungen

Lokale Startvorgaben ändern und vor dem Speichern kontrollieren.

**Bedienung**
Startrolle, bevorzugte Verbindung und LAN-Ziel bearbeiten. Änderungen anwenden oder verwerfen. Vorgaben zurücksetzen betrifft nur diese Einstellungen. Nach einem Neustart dieselben Werte laden. Die gewählte Rolle steuert den Vorschlag im Partiedialog.

**Sonderfälle**
Ungültige Eingaben am Feld markieren und die letzte gültige Konfiguration behalten. Bei ungesicherten Änderungen vor dem Verlassen nachfragen. Keine Profile, Sicherungen oder Spielstände löschen.

[Vorlage in voller Größe](bilder/06-einstellungen.png)

![Einstellungen](bilder/06-einstellungen.png)
