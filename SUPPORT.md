# Support · Hilfe

[Ask a question](https://github.com/schwabischetechnik/dark-messiah-online/discussions) in English or German. [Report a reproducible bug](https://github.com/schwabischetechnik/dark-messiah-online/issues/new/choose). For security issues use [private disclosure](SECURITY.md). This community project has no guaranteed response time.

## FAQ

**Can I download the game here?** No. Bring your own game and [mods](CREDITS.md). This is a source project for testers. The [Windows assistant alpha](https://github.com/schwabischetechnik/dark-messiah-online/releases/tag/v0.3.0-alpha.2) needs a personal invitation from the host.

**Do I need a server?** A trusted LAN can use direct game connections. The Internet experiment and automated save exchange use a private WireGuard relay. The relay operator can see game traffic. Never expose the game and archive ports to the Internet.

**Can I change host or resume automatically?** Keep the same roles. Automatic resume and host migration are unverified. Keep independent backups, including the host's session folder.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| `py -3` fails | Check the Python launcher in a new Command Prompt. Use Python 3.11 or newer. |
| No reply on 27015 | Start the ten-minute host test first. Check that the guest profile is active on exactly one device and the host has a route to its configured endpoint. |
| No reply on 27016 | Expected during the network check. |
| TLS fails | Check the clock, pair and certificate validity. Reissue the pair if expired. Never disable verification. |
| No new archive | Confirm that the watcher is running before saving, the save contains slots 1 and 2, the file is stable and the destination supports hardlinks. Identical versions are skipped. |
| Steam reports “Missing interface” | The direct launch is unresolved. Follow the [isolated experiment](QUICKSTART.md#isolated-internet-experiment). Stop if Steam switches to the original library. |
| The archive is correct but the game will not load | Preserve both copies and record player roles, map and versions. Do not overwrite your working save. |

## Updating and removal

Quit the game, Steam test client and watchers. Deactivate the dedicated tunnel. Back up the entire private folder securely before updating. Check the [change log](CHANGELOG.md). In an unmodified clone run `git pull --ff-only`, repeat the environment checks and compare mod versions before launching. Never replace existing credentials during routine updates.

To uninstall, remove only the project-created menu entry after checking its `X-DarkMessiahOnline` marker. Remove dedicated profiles, retire the relay if unused and keep backups outside the checkout before removing the project directory. Game installations and mods are managed separately. Consult the individual mod instructions and your backup.

Deutsch: [Launcher und Fehlersuche](LAUNCHER.md) · [Windows-Gast](WINDOWS-GAST.md) · [Sicherungen](DUO-SYNC.md) · [Relay](server/README.md)
