# Windows guest assistant

[Deutsch](WINDOWS-GAST.md) · [Host instructions](QUICKSTART.md) · [Build and data paths](windows/README.md)

**[Download the guided Windows x64 setup](https://github.com/schwabischetechnik/dark-messiah-online/releases/download/v0.3.0-alpha.2/Dark-Messiah-Online-Setup.exe)** · [SHA-256 and release notes](https://github.com/schwabischetechnik/dark-messiah-online/releases/tag/v0.3.0-alpha.2)

Save your private **Dark-Messiah-Einladung.dmo** next to the setup and run the installer. Click **Fertigstellen** to launch the German wizard. It detects existing settings and guides you through WireGuard, the connection test, preparing a separate game copy and joining. You can prepare the game before the host is ready. Python is bundled. Never share the invitation. The experimental installer is unsigned. Verify its checksum and keep Windows protection enabled.

![First screen with a sample invitation](windows/welcome.png)

<details>
<summary>English help for the German wizard</summary>

- **Einladung übernehmen** accepts a file found beside the setup. **Einladung auswählen** lets you select your personal .dmo or legacy ZIP. Confirm the sender first.
- **WireGuard herunterladen** opens the official Windows installer download. **WireGuard öffnen** copies the profile path. Import from file with Ctrl+V and Enter. Activate dmgast when the host is ready.
- **Netz testen** checks connectivity when the host is in test mode. **Host ist schon im Spiel** allows a direct check against the live archive service after the host has switched to gameplay.
- **Spiel vorbereiten** helps locate the Steam single-player installation. **Kopie und Mods einrichten** backs it up and installs verified mods in a separate copy. Allow twice the game size plus 512 MiB.
- **Abgleich starten** retrieves missing team saves. **Spiel starten** opens the copy and copies the join command. Check Advanced SDK before Co-op and choose Launch with Mods. Paste the command in the game console. Stop if Steam switches to the original.
- **Partie beenden** stops sync after you verify the latest save and close the game. Deactivate dmgast in WireGuard. Uninstalling keeps the private data, backups, game copy and WireGuard profile.

</details>

<details>
<summary>Legacy ZIP procedure without the assistant</summary>

You can test the network before touching your game. Your host must run a private relay and send you a personal ZIP. There is no shared credential or public download for this package.

## Before the session

1. Install [WireGuard for Windows](https://www.wireguard.com/install/). No router changes are required on the guest PC.
2. Open Command Prompt and run `py -3 --version`. If needed, install [Python for Windows](https://www.python.org/downloads/windows/) with the Python launcher. Verify version 3.11 or newer in a fresh terminal.
3. Accept the ZIP only from your trusted host over an encrypted channel. It contains executable scripts and private keys. Review the scripts before running them. Extract everything into a writable local NTFS folder outside cloud sync.
4. Import `dmgast.conf` in WireGuard. Keep the tunnel off until your host is ready. Never post the ZIP, configuration, screenshots with secrets or Steam codes.

## Connection test

1. Wait for the host to start `mit-gast`. You have ten minutes. Keep Steam gameplay and `start.cmd` closed.
2. Activate **dmgast** and run **netztest.cmd**. Expect a 1,200-byte reply on UDP 27015, silence on UDP 27016 and a successful TLS checksum on TCP 27017. The synthetic save is discarded.
3. Close the test window. If a check fails, share only the redacted error. Deactivate the tunnel if you're done.

## Game preparation

Use your own Steam account. Install **Dark Messiah of Might and Magic Single Player**, reach the main menu once, then quit. Browse local files through Steam and back up the game folder containing `mm.exe` and your saves before installing mods. Confirm the exact versions with your host. The links below may point to newer builds.

| Order | Component | Tested baseline | Destination relative to game root |
| --- | --- | --- | --- |
| 1 | [wiltOS Mod Launcher](https://github.com/KingDavidW/DarkMessiah-ModLauncher-Files) | 2026-03-11 | Alongside mm.exe |
| 2 | [Advanced SDK](https://github.com/KingDavidW/DarkMessiah-AdvancedSDK-Mod-Files) | R2-03.23 | `_mods/advanced_sdk` |
| 3 | [Co-op](https://github.com/KingDavidW/DarkMessiah-Coop-Mod-Files) | A2-03.23 | `_mods/dm_coop` |

Follow each author's installation instructions. Copy the contents of the archive's top folder into the target. Avoid an extra directory level. In Steam, start the single-player title. Enable Advanced SDK before Co-op and choose **Launch with Mods**.

## Joint experiment

Keep WireGuard active. When the host has switched to the actual session, run **start.cmd** and leave it open. It fetches missing archive versions for this pair, including older ones. When the host confirms the map is ready, enter this in the in-game console:

```text
connect 10.77.42.2:27015
```

Check both characters in the same map. After saving, compare the filename next to **Gast gesichert** with the host's confirmation. Copies are in **staende** next to start.cmd. The game does not load them automatically. Quit the game, press Ctrl+C in the sync window and turn the tunnel off. [Report a test](https://github.com/schwabischetechnik/dark-messiah-online/issues/new/choose).

</details>
