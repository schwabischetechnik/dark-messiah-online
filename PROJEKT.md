# Dark Messiah Online – private Kampagne für zwei

Stand 22.12.2026

Wir entwickeln die Erweiterung für ein festes Zweierteam. Jede weitere Gruppe betreibt für das Internetspiel ihren eigenen Server. Wir bieten keinen öffentlichen Spielbetrieb an.

## So spielen wir

- Einer von uns hostet die Kampagne auf seinem PC und speichert dort die Spielstände. Der zweite Spieler tritt als Gast bei. Für die ersten Tests bleiben die Rollen gleich.
- Im LAN spielen wir direkt. Der Speichertest setzt keinen gemieteten Server voraus.
- Für das Internet nutzen wir ein privates Relay. Das ist ein kleiner Server, der die Spieldaten zwischen unseren beiden PCs weiterleitet. Das Spiel selbst läuft auf dem Host.
- Beide PCs bekommen die Adresse des eigenen Relays und jeweils einen persönlichen Zugang. Der Server akzeptiert nur die beiden eingerichteten Spieler. Zugangsdaten lassen sich getrennt austauschen.
- Das Tool enthält keine voreingestellte Adresse unseres Servers. Fehlt die Konfiguration, bleibt das LAN-Spiel verfügbar. Bei einem Ausfall gibt es keinen automatischen Wechsel auf fremde Server.
- Der Host schreibt die gemeinsamen Spielstände. Beide PCs archivieren vollständige Versionen über den [automatischen Abgleich](DUO-SYNC.md). Das Relay speichert keine SAV. Eine öffentliche Lobby, zentrale Benutzerkonten, Cloud-Speicher und ein weltweiter Vermittlungsdienst entfallen.

## Eigener Launcher

[Galerie der sechs Entwürfe](entwurf/index.html) · [Masken und Verhalten](entwurf/MASKEN.md) · [Technische Anleitung](LAUNCHER.md)

Die sechs Masken sind als Linux-Desktopfenster umgesetzt. Start über das Anwendungsmenü oder `./dark-messiah-online`. Das Fenster prüft die Installation, bereitet den Start vor, verwaltet Spielstände und prüft die Verbindung. Der vorhandene Mod-Launcher unter Proton bleibt für den eigentlichen Spielstart zuständig.

## Stand und nächste Schritte

| Schritt | Woran wir den Erfolg erkennen | Stand |
| --- | --- | --- |
| Speicherprototyp | Die getrennte Testkopie erlaubt zwei Spieler in der emulierten Speicherprüfung | Erreicht |
| Gemeinsame Sicherungen, Stufe 1 | Beide besitzen nach dem Speichern dieselbe geprüfte SAV und ältere Versionen | Im Linux-Netzlabor mit synthetischen SAVs geprüft. Windows und echte Partie offen |
| Hostwechsel, Stufe 2 | Der bisherige Gast lädt die Kopie als Host, beide erhalten wieder ihre richtigen Figuren | Zurückgestellt bis zur erfolgreichen Ladeprobe mit festen Rollen. Vor einer Umsetzung Identitätszuordnung, Wahl der gemeinsamen Version und Konflikte bei getrenntem Weiterspielen prüfen |
| Gast ohne Monitor | Launcher, Mod-Fenster und 3D-Spiel laufen auf dem zweiten Rechner | Beide Fenster auf dem L15 unter Xvfb geprüft. GTX 1080 Ti auf dem Testrechner besteht EGL-Pixeltest und Vulkan-Geräteprüfung. Gastfenster und Spiel offen |
| Testautomatisierung | Neue SAV erkennen, sichern, vor dem Laden prüfen und Beobachtungen vergleichen | Mit synthetischen Ständen geprüft |
| Parallelstart auf einem PC | Zwei Spielclients in getrennten Profilen gelangen in eine Lobby | Zwei Mod-Fenster gleichzeitig nachgewiesen. Isolierter Einzelstart mit Mods scheitert an der Steam-Schnittstelle |
| [Spieltest im LAN](DUO-TEST.md) | Nach vollständigem Neustart stimmen Welt, Positionen, Inventar und Fähigkeiten beider Spieler | Offen |
| [Privates Relay](server/README.md) | Beide PCs erreichen aus getrennten Heimnetzen nur ihre eigene Partie. Unbekannte Zugänge werden abgewiesen. Ein Kartenwechsel und 30 Minuten Spiel gelingen | UDP und SAV über das Relay geprüft, Spieltest offen |
| Fortsetzen übers Internet | Beide starten neu, verbinden sich über ihr Relay und erhalten ihre eigenen Figuren zurück | Geplant |
| Unabhängige Installation | Eine andere Gruppe kann mit der Anleitung eine eigene Instanz einrichten, während unser Server ausgeschaltet ist | Geplant |

Die größte offene Frage ist die Zuordnung des Gasts beim Wiederbeitritt. Die isolierten Tests sind im [Testplan](DUO-TEST.md) beschrieben. Falls vollständige Spielstände scheitern, prüfen wir als Rückfalllösung die Wiederherstellung der Charaktere zum Kapitelanfang.

## Erster Netzwerkversuch

Als ersten Ansatz testen wir WireGuard mit einem eigenen Profil je PC. Damit ist eine zusätzliche Einrichtung auf beiden Rechnern verbunden. Die Entscheidung über den dauerhaften Einsatz fällt nach einem Spieltest. Anleitung, Filter und lokales Testnetz liegen unter [server/](server/README.md). Der LAN-Test der Speicherfunktion bleibt davon unabhängig.

## Weitergabe und Betrieb

Jede Gruppe organisiert ihren Server, ihre Zugangsdaten, Wartung und Kosten selbst. Wir geben keine Verfügbarkeits- oder Supportzusage. Spiel- und Mod-Dateien, private Analysen, Serveradressen, Schlüssel, Protokolle und Spielstände bleiben privat.

## Technische Grundlage

Die vorhandene Co-op-Mod bildet die Grundlage für den LAN-Test. Der gemeinsame Spielstand nach dem Neustart und der Beitritt über das private Relay müssen noch im Spiel geprüft werden. Die folgende Tabelle beschreibt die Ausgangsversionen.

| Baustein | Von | Stand | Was er kann | Quellcode |
| --- | --- | --- | --- | --- |
| [Mod-Launcher](https://github.com/KingDavidW/DarkMessiah-ModLauncher-Files) | wiltOS | 11.03.2026 | Lädt Mods und deren DLL-Module, Reihenfolge, Korrekturen | nein |
| [Advanced SDK](https://github.com/KingDavidW/DarkMessiah-AdvancedSDK-Mod-Files) | wiltOS | R2-03.23 | Hooks und Erweiterungen der Engine | nein |
| [Co-op-Mod](https://github.com/KingDavidW/DarkMessiah-Coop-Mod-Files) | wiltOS | A2-03.23 | Lobby, Levelwechsel für alle, angepasste Karten, 2 Spieler | nein |

Lokal installiert unter `~/.steam/debian-installation/steamapps/common/Dark Messiah Might and Magic Single Player/`. Die separat angelegte Testkopie liegt unter `privat/duo/`.

**Bausteine, die schon da sind:** die Konsolenbefehle `DumpInventory`, `give`, `GiveWeapon`, `GiveItem`, `GiveGold`, `GiveSkillPoints`, `skills_set` und `skills_add`. Der Co-op-Server läuft mit `sv_cheats 1`, die Befehle sind also nutzbar. Eine Testdatei zum Auslesen liegt in `_mods/dm_coop/content/cfg/speichertest.cfg` (im Spiel: `exec speichertest`).

## Quellen

- [Co-op-Mod-Dateien (GitHub)](https://github.com/KingDavidW/DarkMessiah-Coop-Mod-Files)
- [Advanced SDK (GitHub)](https://github.com/KingDavidW/DarkMessiah-AdvancedSDK-Mod-Files)
- [Mod-Launcher (GitHub)](https://github.com/KingDavidW/DarkMessiah-ModLauncher-Files)
- [ModDB: Dark Messiah: Co-op](https://www.moddb.com/mods/dark-messiah-co-op)
- [wiltOS Co-op-Projektseite](https://www.wiltostech.com/creations/dm/coop/)
- [PC Gamer-Artikel](https://www.pcgamer.com/games/action/dark-messiah-of-might-and-magic-gets-co-op-mode-and-extra-content-thanks-to-the-mod-communitys-collaboration-with-ubisoft-to-see-it-all-come-together-has-been-very-emotional-for-us/)
- [Wccftech: Co-op-Mod verfügbar](https://wccftech.com/dark-messiah-of-might-and-magic-rtx-remix-mod-gets-new-trailer-online-co-op-mod-now-available/)
