# Dark Messiah Online

**Experimenteller Linux-Launcher für eine Koop-Kampagne zu zweit in Dark Messiah of Might and Magic.** Der Host spielt mit Steam und Proton. Der Gast kann über LAN oder ein eigenes WireGuard-Relay beitreten. Der [Spielstandabgleich](DUO-SYNC.md) archiviert erkannte Zwei-Spieler-Spielstände auf beiden Rechnern.

**[Windows-Gast vorbereiten → Schritt-für-Schritt-Anleitung](WINDOWS-GAST.md)**

> **Entwicklungsstand vom 22.12.2026** · Der Netztest mit zwei Linux-Clients über ein echtes Relay und die Übertragung einer synthetischen SAV sind gelungen. Der Start über Steam mit Mods, der Windows-Beitritt und das gemeinsame Laden einer echten Partie sind noch offen.

![Entwurf der Startansicht des Launchers](entwurf/bilder/01-start.png)

## Voraussetzungen

Beide Spieler brauchen eine eigene Spielinstallation und die [passenden Mods von wiltOS](PROJEKT.md#technische-grundlage). Das Projekt enthält eigene Werkzeuge und Entwürfe. Spiel, Mods und persönliche Zugänge beschafft jedes Team selbst. Es gibt keinen öffentlichen Spielserver.

- **Linux-Host** · [Launcher und Abhängigkeiten](LAUNCHER.md) prüfen. Die Werkzeuge erwarten die dort beschriebene Steam-Installation. Die Testkopie passt die Speicherprüfung nur in einer Kopie der unterstützten Engine an. Vor dem Test Spielstände sichern.
- **Internet** · [Eigenes Relay einrichten](server/README.md#standardvariante-ohne-vorgegebene-schnittstelle), [Zertifikate anlegen](DUO-SYNC.md#einmal-pro-zweierteam) und das persönliche Gastpaket vertraulich übergeben. Jedes Team verwendet eigene Schlüssel.
- **Ohne Spiel** · Mit Python ab 3.11 und OpenSSL 3 im Projektordner die automatisierten Tests ausführen.

```bash
python3 -B -m unittest discover -s werkzeuge -p 'test_*.py'
```

Für den Windows-Gast zuerst den [Netztest](server/README.md#aktive-vm-und-echter-relaytest) und anschließend den [isolierten Start mit Relay](STEAM-TEST.md#internetpartie-mit-windows-gast) verwenden.

## Auf dem eingerichteten Rechner starten

1. Im Anwendungsmenü **Dark Messiah Online** wählen oder im Projektordner `./dark-messiah-online` ausführen.
2. Unter **Einrichtung** die Installation und die Testkopie prüfen. Für den ersten Versuch unter **Verbindung** die Option **LAN** wählen.
3. Der Host wählt **Neue Kampagne**, der Gast **Beitreten**. Im LAN braucht der Gast die lokale IPv4-Adresse des Hosts. Für diesen Test ist kein Internetserver erforderlich.

**Nächster Test** ist die [Speicherprobe mit zwei echten Spielclients](DUO-TEST.md). Die Oberfläche, die isolierten Speicherprüfungen und der UDP-Test im Labor liefen erfolgreich. Ob nach dem Neustart beide Spieler ihre eigenen Figuren samt Inventar wiederbekommen, ist offen.

Für den [Gast ohne Monitor](DUO-TEST.md#ohne-monitor) stehen getrennte Grafik- und Mod-Fenstertests bereit. Die [Duo-Probe](DUO-TEST.md#im-spiel) vergibt pro Versuch einen neuen Namen, prüft die SAV, sichert sie und vergleicht die Beobachtungen beider Spieler.

Der [lokale Paralleltest](DUO-TEST.md#paralleltest-mit-einer-installation) erreicht zwei gleichzeitige Mod-Fenster. Der direkte Spielstart scheitert an der Steam-Schnittstelle. Der [getrennte Steam-Client](STEAM-TEST.md) erreicht die persönliche Anmeldung. Der Spielstart aus dieser Sitzung steht aus.

## Wo steht was?

| Thema | Dokument |
| --- | --- |
| Bedienung, Voraussetzungen und Prüfungen | [Launcher](LAUNCHER.md) |
| Spielstand schreiben, laden und vergleichen | [LAN-Test](DUO-TEST.md) |
| Gemeinsame Sicherungen und Windows-Gast | [Abgleich](DUO-SYNC.md) |
| Privates Relay, IPv6 und IPv4 | [Server und Testnetz](server/README.md) |
| Ziele, Versionsstand und Grenzen | [Projektplan](PROJEKT.md) |
| Ursprüngliche Gestaltung | [Masken](entwurf/MASKEN.md) und [Galerie](entwurf/index.html) |

## Was lokal bleibt

Das Repository enthält weder Spiel noch Mods, Proton-Profil, persönliche Schlüssel oder Spielstände. Die Testkopie und Sicherungen unter `privat/` liegen außerhalb von Git. Vor einem Rechnerwechsel die eigenen Daten separat sichern. Der Launcher braucht die Bilder aus `entwurf/bilder/`.

Die Einrichtung auf einem frischen Rechner, die Windows-Version und die Internetpartie sind noch offen.
