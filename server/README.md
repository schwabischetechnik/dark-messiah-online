# Privates Relay für zwei Spieler

Stand 22.12.2026. Dieser Versuch nutzt WireGuard als schmalen VPN-Tunnel für die beiden Spielrechner. Der Host führt die Kampagne und speichert lokal. Für LAN-Partien bleibt die direkte Verbindung erhalten. Für jede Gruppe werden eine eigene Serveradresse und eigene Schlüssel benötigt.

## Lokal nachstellen

Im Projektordner unter Linux `bash server/labor.sh` ausführen. Erforderlich sind Bash, Python ab 3.11, OpenSSL 3, util-linux, iproute2, procps, wireguard-tools, nftables und ein Kernel mit WireGuard, veth und freigegebenen Benutzer- und Netzwerk-Namensräumen. Das Labor erstellt isolierte virtuelle Netze mit temporären Schlüsseln. Es braucht keinen Internetzugang, keinen Spielclient und keinen gemieteten Server. Die IP-Weiterleitung und die Filter werden nur im simulierten Server eingerichtet.

| Test | Ergebnis am 17.12.2026 |
| --- | --- |
| Gast sendet 1.200 zufällige Bytes an den Host über UDP 27015 | Identische Antwort |
| Gast sendet an UDP 27016 mit aktivem Echo-Dienst | Keine Antwort, Paket im Filter gezählt |
| Gast wechselt zu einem fremden Schlüssel | Keine Antwort auf UDP 27015 |
| Gast lädt das ursprüngliche Profil erneut | Identische Antwort |
| Zwei synthetische Versionen derselben SAV über TCP 27017 | Bytegleiche Archive, zweiter Abruf ohne Duplikate |
| Gast mit gültigem Tunnel und fremdem TLS-Zertifikat | Abgewiesen |
| Server fährt die Schnittstelle herunter | Eigene Filtertabelle entfernt |

Das Labor verwendet standardmäßig Modus 64. Die erste Ziffer bezeichnet den Anschluss des Hosts, die zweite den des Gasts. Die Prüfungen liefen mit `bash server/labor.sh 64`, ebenso mit 66, 44 und 46. Ein IPv6-Anschluss hat im Labor keine IPv4-Adresse auf der äußeren Schnittstelle. Im Tunnel bleiben die privaten IPv4-Adressen gleich. Die Tests simulieren zwei getrennte Verbindungen zum Server, ohne NAT. Sie messen weder die Latenz im Internet noch das Verhalten von Dark Messiah. Die Testadressen 192.0.2.x und 2001:db8::/32 sind Platzhalter.

### IPv4-Portweiterleitung

Am 22.12. zusätzlich mit `bash server/labor.sh 64-nat` geprüft. Ein vierter Netzwerkbereich leitet den IPv4-Gast von UDP 51821 an UDP 51820 der simulierten VM weiter. Der Spielhost erreicht die VM direkt über IPv6 auf UDP 51820. Beide Handshakes, UDP-Echo, Sperrtests, TLS-Sicherungen und Wiederverbindung bestanden. Kein Test des echten Servers.

`dmduo.nft` schützt nur den Tunnelverkehr und wird mit der Schnittstelle entfernt. Für eine öffentlich erreichbare VM zusätzlich eine eigenständige dauerhafte Eingangsfirewall einrichten. Internen SSH-Verwaltungsweg, bestehende Verbindungen und notwendiges ICMPv6 erhalten. Aus dem Internet für den Dienst nur WireGuard zulassen. Die Portweiterleitung auf dem äußeren Host auf die richtige öffentliche IPv4 und UDP 51821 begrenzen. Vorhandene Zuordnungen unberührt lassen.

## Aktive VM und echter Relaytest

Seit 22.12. läuft auf der Debian-13-VM wg-quick@wg0 mit Autostart. Die Grundfirewall erwartet wg0. Der Generator mit `--wg0 --ipv4-port 51821` erstellt dafür wg0.conf unter dem gewählten Ziel sowie dmduo.nft mit Schnittstelle wg0. Die produktiven Profile in privat/zugang nicht neu erzeugen. Das Serverprofil liegt auf der VM unter /etc/wireguard/wg0.conf, die Filterdatei unter /etc/nftables.d/dmduo.nft. Die Tabelle inet dmduo wird beim Firewallstart und vor dem Tunnelstart jeweils atomar ersetzt. Sie bleibt beim Stoppen des Tunnels aktiv. Die Grundfirewall in inet filter bleibt unverändert. Änderungen vorab mit `nft -c -f /etc/nftables.conf` prüfen. Zum Abschalten auf der VM `systemctl disable --now wg-quick@wg0` verwenden. Vor Änderungen die eigene Konfiguration sichern.

Im Projektordner ohne sudo ausführen. Die folgenden Tests nutzen echte WireGuard-Profile. Keine zweite Instanz desselben Profils gleichzeitig betreiben, da der Endpunkt sonst zwischen Clients wechseln kann.

- `python3 -B server/relaytest.py test` startet zwei temporäre Netzwerkbereiche auf dem L15. Die verschlüsselten UDP-Datagramme verlassen den Rechner über vorab verbundene Sockets zu den beiden öffentlichen Endpunkten. Nur temporäre TLS-Zertifikate und eine synthetische SAV.
- `python3 -B server/relaytest.py paket` prüft zusätzlich die erzeugten TLS-Zugänge und den Gastcode lokal unter Linux. Vor beiden Tests muss der Windows-Tunnel inaktiv sein.
- `python3 -B server/relaytest.py mit-gast` startet nur die Hostseite. Der Gast aktiviert sein importiertes Profil und startet netztest.cmd, sobald der Host bereit ist. Das Fenster dafür ist zehn Minuten offen. Währenddessen Spiel und start.cmd geschlossen lassen. Der Test endet nach Bestätigung einer synthetischen SAV. Das reguläre Archiv wird nicht freigegeben.
- Die eigene Konfiguration für das WireGuard-Programm am Windows-PC ist dmgast.conf. Das private Paket `privat/Dark-Messiah-Gast.zip` wird mit `python3 -B server/gastpaket.py` aus dem eingerichteten DuoSync-Gastordner und dem Gastprofil erstellt. Es enthält Schlüssel, ist selbst unverschlüsselt und darf nur vertraulich an den vorgesehenen Gast gehen. Keine Server- oder Hostprofile beilegen.

Auf der echten VM wurden beide Handshakes, der UDP-Test und die bytegleiche Übertragung über TLS bestätigt. Beide Clients liefen dabei auf dem L15. Windows, zwei getrennte Anschlüsse und der echte Spielverkehr stehen noch aus.

## Standardvariante ohne vorgegebene Schnittstelle

| Datei | Ziel | Funktion |
| --- | --- | --- |
| dmduo.conf | Privater Linux-Server | Zwei öffentliche Peer-Schlüssel, eigener privater Schlüssel, UDP 51820 |
| dmduo.nft | /etc/wireguard/dmduo.nft auf dem Server | Filter für den Spielverkehr |
| dmhost.conf | Host | 10.77.42.2, Route zum Gast |
| dmgast.conf | Gast | 10.77.42.3, Route zum Host |

Die folgenden Beispieladressen durch die öffentlichen IP-Adressen desselben Servers ersetzen. Der erste Wert ist die Serveradresse für den Host. Ohne `--gast-server` benutzen beide dieselbe Adresse. IPv6 ohne eckige Klammern eingeben. Der Generator setzt die Klammern im Profil selbst.

```bash
python3 server/profile_erstellen.py 2001:db8:1::1 privat/zugang --gast-server 192.0.2.5
```

Das Ziel muss neu sein, der übergeordnete private Ordner muss existieren. Der Generator erzeugt alle drei privaten Schlüssel auf dem ausführenden Rechner. Die Profile getrennt und vertraulich übertragen. Nur die jeweils vorgesehene Datei weitergeben. Bei Gerätewechsel kann der öffentliche Schlüssel des betroffenen Rechners im passenden Peer-Abschnitt des Servers ersetzt werden.

Bei abweichendem öffentlichem IPv4-Port zusätzlich `--ipv4-port 51821` an den Generator übergeben. Dies betrifft beide Spielerprofile, sofern sie IPv4 nutzen. IPv6 und ListenPort der VM bleiben auf 51820. Ohne Option gilt für alle 51820. Bei NAT muss die äußere Firewall den gewählten Port zur VM weiterleiten.

## Einrichtung der Standardvariante

1. Prüfen, ob das Netz 10.77.42.0/24 auf den Rechnern frei ist. Der Host braucht hier eine erreichbare IPv6 am Server. Für einen reinen IPv4-Gast muss derselbe Server zusätzlich per IPv4 erreichbar sein. Es gibt keine fest eingetragene öffentliche Serveradresse.
2. Auf einem eigenen Linux-Server die bestehende Firewall und Weiterleitung prüfen. Für den Tunnel UDP 51820 auf der VM über die gewählten öffentlichen Endpunkte erreichbar machen. Der Spielport braucht am Server keine öffentliche Freigabe. Der Versuch setzt IPv4-Weiterleitung voraus. Auf einem bestehenden Server deren Auswirkungen auf andere Schnittstellen separat prüfen.
3. Filter und Serverprofil gemeinsam unter /etc/wireguard bereitstellen. Profil nur für root lesbar machen. Schnittstelle dmduo über wg-quick starten. Die Filterdatei ergänzt die vorhandene Firewall. Deren Regeln können den Verkehr weiterhin blockieren. Beim Neustart auf doppelte Filtertabellen achten, besonders nach einem abgebrochenen Start. Beim Stoppen mit wg-quick down dmduo wird die eigene Tabelle entfernt.
4. Beide PCs importieren jeweils ihr Profil. Der Host muss UDP 27015 auf der Tunneladresse vom Gast annehmen. Im Spiel direkt mit `connect 10.77.42.2:27015` testen. Broadcast-Suche ist nicht vorgesehen.
5. Prüfen, ob die Mod den Tunnel bei sv_lan akzeptiert, ob weitere Ports nötig sind und ob ein Kartenwechsel, 30 Minuten Spiel und ein Neustart mit Spielstand gelingen. Falls der Host den Tunnel nicht akzeptiert, zuerst Bindung, LAN-Prüfung und Ports untersuchen. Dies ist noch keine Freigabe für den Dauerbetrieb.

Die Filter erlauben vom Gast zum Host UDP an Port 27015 und TCP an Port 27017 für die [gemeinsamen Sicherungen](../DUO-SYNC.md) und in Gegenrichtung zugehörige Antworten. Die Profile routen nur die jeweils andere Spieladresse. Der Server beendet beide Tunnel und kann den Spielverkehr lesen. Der SAV-Abgleich nutzt zusätzlich gegenseitig authentifiziertes TLS zwischen beiden PCs. Der Spielverkehr erhält diese zusätzliche Verschlüsselung nicht.

Grundlagen sind [WireGuard Quick Start](https://www.wireguard.com/quickstart/) und [Cryptokey Routing](https://www.wireguard.com/#cryptokey-routing).
