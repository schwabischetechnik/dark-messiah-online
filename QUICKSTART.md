# Linux host and relay guide

[Windows guest](WINDOWS.md) · [German launcher manual](LAUNCHER.md) · [Known limitations](SUPPORT.md)

## Choose a test

- **Without Steam or a server:** follow [the test instructions](CONTRIBUTING.md). The optional Linux lab uses temporary keys and namespaces.
- **Network only:** set up the relay below and run the paired network test. No Steam account is needed for this step.
- **Game:** prepare the Linux host and the [Windows guest](WINDOWS.md#game-preparation). An end-to-end session is unverified. Use disposable test data.

```bash
git clone https://github.com/schwabischetechnik/dark-messiah-online.git
cd dark-messiah-online
```

## Linux host

The desktop targets Debian-style Steam at `~/.steam/debian-installation`, an X session, system Python 3.11+, PyGObject, GTK 3 and WebKitGTK 4.1. Install the single-player game (Steam app 2100), Proton Experimental and [matching mods](WINDOWS.md#game-preparation). Back up the entire installation and your saves before modifying anything. Run the unmodified game once under Proton to create its profile. Exit the game.

```bash
python3 -B werkzeuge/launcher.py pruefen
python3 -B werkzeuge/launcher.py einrichten
```

The second command previews setup. Resolve missing dependencies and version mismatches first. Allow space for a full copy, a Proton profile and a temporary library. Only after reviewing the preview:

```bash
python3 -B werkzeuge/launcher.py einrichten --ausfuehren
./dark-messiah-online
```

Setup adjusts the two-player save check in the separate engine copy under `privat/duo`. Existing copies are preserved. **Einrichtung** checks the installation. **Verbindung** selects LAN or relay. **Partie** opens session controls. For the isolated Internet experiment use the terminal instructions below instead of the regular launcher start.

## Relay

Use one trusted Linux server per pair. The server sees game traffic. Save transfers use mutual TLS between the two PCs. Confirm that 10.77.42.0/24 is unused. You need Linux WireGuard, wg-quick, iproute2, nftables, Python 3.11+ and OpenSSL 3. On the host, replace both documentation addresses with reachable addresses of your own relay. For one address omit the guest override.

```bash
mkdir -p -m 700 privat
python3 -B server/profile_erstellen.py 2001:db8:1::1 privat/zugang --gast-server 192.0.2.5
python3 -B werkzeuge/duosync.py einrichten
python3 -B windows/invitation.py
```

Generate each pair once. Do not overwrite or reuse another team's profiles.

1. Transfer only the **server** files `privat/zugang/dmduo.conf` and the repository file `server/dmduo.nft` securely to the server's /etc/wireguard directory. Keep the profile readable by root only. Check the [filter](server/dmduo.nft) and the existing firewall before enabling IPv4 forwarding. Retain your administrative access and restrict forwarding to the intended peers. The project filter covers the tunnel only.
2. Allow the WireGuard UDP listener (default 51820) on the external server firewall. If using NAT, match the external port to the profiles. Keep game UDP 27015 and archive TCP 27017 internal to the tunnel. Start the default profile with `sudo systemctl enable --now wg-quick@dmduo` on the relay. The alternative wg0 layout has [different paths](server/README.md#aktive-vm-und-echter-relaytest).
3. Keep dmhost.conf on the host. Send only `privat/Dark-Messiah-Einladung.dmo` to the intended guest over a confidential channel. The invitation itself is unencrypted. The legacy ZIP created with `python3 -B server/gastpaket.py` is also accepted.
4. Run `python3 -B server/relaytest.py mit-gast` on Linux. Have the guest follow the [connection test](WINDOWS.md#connection-test) within ten minutes. Wait for completion before switching to gameplay. Local two-client probes use the same credentials and must never overlap a live guest.
5. To retire the default relay, run `sudo systemctl disable --now wg-quick@dmduo` on the server. Review any dedicated forwarding and firewall changes. Remove only rules you created for this service.

## Isolated Internet experiment

The tested host also uses SteamLinuxRuntime_4, Steamworks Shared, util-linux, Bubblewrap with temporary overlays, unprivileged user and network namespaces, slirp4netns, /dev/net/tun, Xephyr, Metacity, D-Bus, xauth, xprop, xdpyinfo and GNOME Terminal. See the [detailed environment](STEAM-TEST.md). The existing machine-specific Steam checks may reject other setups.

1. Run `python3 -B werkzeuge/steamclient.py pruefen` before connecting. Then use `python3 -B werkzeuge/steamclient.py partie`. This opens a separate session with its own host tunnel and archive watcher. Keep the terminal open. Never run another host watcher at the same time.
2. Sign in personally inside the separate Steam window. Steam can upload diagnostics and cloud saves. Check cloud settings, updates and `python3 -B werkzeuge/steamclient.py status` in another terminal. Stop on conflicts or an unverified copy.
3. In the isolated library select app 2100, Proton Experimental, Advanced SDK then Co-op. Choose **Launch with Mods**. Confirm the map and two-player capacity before asking the guest to join. This is the current experimental boundary.
4. Confirm the same filename on both PCs before quitting. Each isolated run starts with an empty `privat/partie.*` folder that persists after shutdown. The host archive is `privat/duosync/host/staende`. Keep both. There is no automatic restore into the next isolated session.
