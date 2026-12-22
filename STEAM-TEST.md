# Steam und Testkopie auf dem L15

Der Einzeltest erreicht das Anmeldefenster von Steam. Ob die Anmeldung den bisherigen Fehler „Missing interface“ beim Spielstart behebt, ist offen. Die bisherige [Startprobe](DUO-TEST.md#steam-startkette-prüfen) führt nur die Programme nach dem Steam-Client aus. Der neue Test startet den Client selbst.

## Internetpartie mit Windows-Gast

1. Erst den [gemeinsamen Netztest](server/README.md#aktive-vm-und-echter-relaytest) abschließen. Beim Wechsel zur Partie bleibt der Windows-Tunnel aktiv. Keine parallelen Relaytests oder zweiten Hostprozesse starten.
2. Auf dem L15 im Projektordner `python3 -B werkzeuge/steamclient.py partie` verwenden. Das Terminal startet den Modus `duo`. Es zeigt den neuen, dauerhaft erhaltenen Ordner `privat/partie.*` für mm/SAVE sowie den Protokollordner an. Steam und Proton bleiben temporär. Jede Sitzung beginnt leer. Eine frühere Partie wird nicht automatisch geladen.
3. Der Host verbindet sich im privaten Netzbereich per WireGuard mit dem Relay. Steam nutzt weiter tap0 für den Internetzugang. Erforderlich sind zusätzlich wg, setpriv, IPv6 am L15 und die vorbereiteten Hostprofile. Der Speicherabgleich startet außerhalb der Spielumgebung und schreibt in das bisherige Hostarchiv. Keine separate Hostüberwachung starten. Der Gast startet jetzt `start.cmd` für den Abgleich. Dieser überträgt auch fehlende ältere Duo-Versionen des Teams.
4. Ab Schritt 2 des folgenden Ablaufs anmelden und prüfen. Erst bei laufender Co-op-Karte den Beitritt zu `10.77.42.2:27015` versuchen. Vor Sitzungsende im privaten start.log „Host gesichert“ und „Gast bestätigt“ mit „Gast gesichert“ unter Windows vergleichen. Die separate Duo-Probe beobachtet einen anderen Ordner.

**Entwicklungstest ohne Steam:** `python3 -B werkzeuge/steamclient.py netzprobe` verwendet beide echten Tunnelprofile. Nur bei inaktivem Windows-Tunnel und ohne laufende Partie starten. Test-SAV, Zertifikate und Archive sind temporär. Die Probe prüft die Routen, UDP und den automatischen SAV-Abgleich mit einem zweiten Linux-Netzbereich.

## Einzeltest ohne Relay

Im Projektordner auf dem Linux-Desktop ausführen. Für die Statusabfrage ein zweites Terminal in derselben Benutzersitzung verwenden.

```bash
python3 -B werkzeuge/steamclient.py pruefen
python3 -B werkzeuge/steamclient.py desktop
```

1. **pruefen** baut die Bibliothek temporär auf und prüft sie ohne Steam-Start und ohne Internetzugang. **desktop** öffnet für die gesamte Sitzung ein eigenes GNOME-Terminal. Dieses Terminal offen lassen. Bei manuellem Aufruf aus einem dauerhaft offenen Terminal geht auch **start**. Der Start wiederholt die Prüfung, startet Xephyr und gibt dem getrennten Netz über slirp4netns Internetzugang. Steam kann Updates und Diagnoseberichte übertragen. Am 17.12. wurde vor der Anmeldung trotz der vom Debian-Startskript übergebenen Optionen -nominidumps und -nobreakpad ein Diagnosebericht hochgeladen. Die protokollierte Antwort lautete `Discarded=1`.
2. Metacity übernimmt im Testfenster den Eingabefokus. Steam erhält -cef-disable-gpu für die eingebettete Weboberfläche. Im Fenster **Dark Messiah Online | Steam-Test** auf „Sign in to Steam“ warten. Nur der Kontoinhaber meldet sich selbst an. Zugangsdaten, QR-Bilder und Steam-Guard-Codes weder senden noch protokollieren. Kein Start über das normale Systemmenü.
3. Vor dem Spielstart und nach Updates im zweiten Terminal `python3 -B werkzeuge/steamclient.py status` ausführen. Nur bei positivem Nachweis des isolierten Clients und der Duo-Dateien fortfahren. Ohne Spielstart ist ein noch fehlendes Proton-Profil normal. Ein anderer Prozessnamensraum kann die Statusprüfung verhindern.
4. Vor einem Spielstart Steam Cloud für das Spiel prüfen. Bei unklarer Synchronisation, Konflikten oder Änderungen am Spielbestand abbrechen. Die Isolation schützt die lokalen Originaldateien. Online-Aktivitäten des angemeldeten Kontos wie Cloud-Synchronisation können weitere Geräte betreffen.
5. Nur in der getrennten Bibliothek App 2100 mit Proton Experimental verwenden. Im Mod-Fenster Advanced SDK vor Co-op prüfen und erst dann „Launch with Mods“ wählen. Nach dem Start die Statusabfrage wiederholen. Erst bei laufender Karte mit nachgewiesenen Co-op-Modulen, `sv_lan`, `status` und Spielerlimit einen Spielnachweis eintragen. Der Einzeltest mit desktop hat keine Verbindung zum privaten WireGuard-Labor.
6. Zum Beenden im Testfenster Steam vollständig beenden. Das Programm schließt Xephyr und entfernt sein Test-Home. Das Schließen des äußeren Fensters bricht die Sitzung ab. Beim Einzeltest mit desktop bleiben Änderungen am Spiel, SAVs und das neue Proton-Profil flüchtig. Keine wertvollen Spielstände darin anlegen. Die Duo-Synchronisation beobachtet diesen Speicherort nicht.

## Trennung und lokale Voraussetzungen

- Debian-Steam unter ~/.steam/debian-installation, App 2100, Proton Experimental, SteamLinuxRuntime_4 und Steamworks Shared mit den vier geprüften Manifesten. Der Test übernimmt Programmdateien und diese Manifeste ohne LastOwner. Keine Übernahme von config, userdata, ssfn-Dateien, Bibliotheksliste, Sitzung, Shadercache oder Proton-Profil. Der Steam-Client kann bei jedem Test neu aktualisiert werden.
- Ein eigenes Home liegt während der Sitzung unter `privat/steamtest.*/home`. Bei hartem Prozessabbruch können dort private Sitzungsdaten zurückbleiben. Nicht weitergeben oder für weitere Tests wiederverwenden. Diagnose unter `privat/steamlog.*/start.log` bleibt nach dem Test privat erhalten. Am L15 wurden während der Aktualisierung rund 7,4 GiB temporär belegt.
- Im Mount-Namensraum liegt unter dem üblichen Spielpfad ausschließlich das Overlay von privat/duo. Beim Einzeltest verdeckt ein leeres tmpfs mm/SAVE. Die Probe vergleicht Home, Namensräume und Dateikennungen, prüft die Engine und Mods und testet temporäre Schreibvorgänge. Vor dem Start des Clients prüft sie erneut im endgültigen Namensraum.
- Erforderlich sind Python 3, unshare, Bubblewrap mit temporärem Overlay, unprivilegierte Benutzernamensräume, D-Bus, iproute2, ein X-Desktop, Xephyr, Metacity, xprop, GNOME-Terminal für desktop, xauth, xdpyinfo und /dev/net/tun. Das eigene X-Fenster verwendet ein Einmal-Cookie und keinen TCP-Listener. Der Zugriff auf den lokalen Rechner über die Loopback-Weiterleitung von slirp ist abgeschaltet. Das Netz ist kein Filter für Internetziele.
- Alternativ zum Systemprogramm slirp4netns wurde das Debian-Paket 1.2.1-1.1 amd64 mit `apt-get download slirp4netns` in privat/steamwerkzeuge geladen, die SHA-256-Summe mit den APT-Metadaten verglichen und das Paket dort mit `dpkg-deb -x` entpackt. Der lokale Ersatz wird zusätzlich per SHA-256 geprüft. Keine Systeminstallation. libslirp.so.0 war bereits vorhanden.
