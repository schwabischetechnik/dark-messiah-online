![Dark Messiah Online · Zwei Abenteurer vor der Zitadelle](docs/assets/brand/banner.jpg)

[English](README.md) · [Projektseite](https://schwabischetechnik.github.io/dark-messiah-online/de.html) · [Windows-Gast](WINDOWS-GAST.md) · [Linux-Host](STEAM-TEST.md) · [Roadmap](ROADMAP.md) · [Diskussionen](https://github.com/schwabischetechnik/dark-messiah-online/discussions)

[![Tests](https://github.com/schwabischetechnik/dark-messiah-online/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/schwabischetechnik/dark-messiah-online/actions/workflows/checks.yml)
[![Code unter MIT](https://img.shields.io/badge/Code-MIT-396458)](LICENSE)

# Dark Messiah Online

Heute zu zweit losspielen und morgen mit beiden Figuren samt Ausrüstung weitermachen. Das ist unser Ziel für *Dark Messiah of Might and Magic*. Die [wiltOS-Mods](CREDITS.md) ermöglichen Koop. Wir entwickeln den Linux-Launcher, die private Netzwerkverbindung und die Sicherung gemeinsamer Spielstände.

> **Experimenteller Stand.** Eine echte Zweierpartie und die Wiederaufnahme sind noch offen. Der [Gastassistent für Windows](https://github.com/schwabischetechnik/dark-messiah-online/releases/tag/v0.3.0-alpha.1) ist als Alpha verfügbar. Es gibt keinen öffentlichen Spielserver. Vor Tests Spiel und Spielstände sichern.

## Welchen Einstieg brauchst du?

| Rolle | So geht es los |
| --- | --- |
| Gast unter Windows | [Checkliste abarbeiten](WINDOWS-GAST.md). Die persönliche Einladung kommt vertraulich vom Host. |
| Host unter Linux | [Launcher und Voraussetzungen](LAUNCHER.md) prüfen. Beide Spieler brauchen ein eigenes Spiel und passende Mods. Für den Internettest [isolierten Steam-Start](STEAM-TEST.md) nutzen. |
| Serverbetreiber | [Privates Relay einrichten](server/README.md), [Zertifikate erstellen](DUO-SYNC.md) und erst den [Netztest](server/README.md#aktive-vm-und-echter-relaytest) durchführen. |
| Tester | [Spielprobe im LAN](DUO-TEST.md) oder [automatisierte Tests ohne Spiel](CONTRIBUTING.md) ausprobieren. |

## Einblick in den Launcher

[![Startansicht mit Beispieldaten](docs/assets/screens/start.webp)](https://schwabischetechnik.github.io/dark-messiah-online/de.html#gallery)

[Alle sieben Ansichten ansehen](https://schwabischetechnik.github.io/dark-messiah-online/de.html#gallery) · [Gestaltungsentwürfe](entwurf/MASKEN.md)

Die Aufnahmen zeigen die umgesetzte Oberfläche in Chromium mit simulierten Zuständen. Das Desktopfenster verwendet GTK und WebKitGTK.

## Was haben wir geprüft?

- **Linux** · Der Launcher und beide Mod-Fenster liefen im Test. Der isolierte Steam-Client erreichte die Anmeldung. Eine spielbare Karte steht aus.
- **Netzwerk** · Zwei getrennte Linux-Netzbereiche erreichten ein echtes Relay über IPv4 und IPv6. Der Gast unter Windows an einem zweiten Anschluss steht noch aus.
- **Spielstände** · Die synthetische Testdatei mit zwei Spielerplätzen kam bytegleich an. Erst der Neustart mit beiden Spielern zeigt, ob die Inventare und Fähigkeiten erhalten bleiben.

## Wie läuft die Verbindung?

```mermaid
flowchart LR
  H["Linux-Host"] <-->|WireGuard| R["Eigenes Relay"]
  R <-->|WireGuard| G["Windows-Gast"]
  H -.->|Alternativ direkt im LAN| G
```

Der Host führt das Spiel. Das Relay kann die Spielpakete lesen. Die Übertragung der Spielstände ist zusätzlich zwischen beiden Rechnern per TLS geschützt.

```mermaid
flowchart LR
 A[Neue SAV] --> B{Platz 1 und 2?}
 B -->|Ja| C[Hostarchiv]
 B -->|Nein| D[Überspringen]
 C -->|Abruf| E[Prüfsumme prüfen]
 E --> F[Gastarchiv]
 F --> G[Empfang bestätigen]
```

Beide behalten ein Archiv. Das Laden erfolgt separat beim bisherigen Host. [Spielstände und Wiederherstellung](DUO-SYNC.md)

[Projektplan](PROJEKT.md) · [Fehlersuche](LAUNCHER.md#wenn-etwas-nicht-funktioniert) · [Sicherheitsmeldungen](SECURITY.md) · [Änderungen](CHANGELOG.md) · [Mitwirken](CONTRIBUTING.md)

Eigenständiges Fanprojekt. Eigener Quellcode und Dokumentation stehen unter [MIT](LICENSE). [Bildmaterial und Drittanbieter](CREDITS.md) werden getrennt behandelt. Spiel, Mods, Schlüssel und Spielstände gehören nicht ins Repository.
