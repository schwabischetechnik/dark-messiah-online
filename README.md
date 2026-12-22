![Dark Messiah Online · two adventurers overlooking a ruined citadel](docs/assets/brand/banner.jpg)

[Deutsch](README.de.md) · [Project site](https://schwabischetechnik.github.io/dark-messiah-online/) · [Windows guest](WINDOWS.md) · [Linux host](QUICKSTART.md) · [Roadmap](ROADMAP.md) · [Discussions](https://github.com/schwabischetechnik/dark-messiah-online/discussions)

[![Checks](https://github.com/schwabischetechnik/dark-messiah-online/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/schwabischetechnik/dark-messiah-online/actions/workflows/checks.yml)
[![Code license MIT](https://img.shields.io/badge/code-MIT-396458)](LICENSE)
![Experimental](https://img.shields.io/badge/stage-experimental-985a25)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-345268)

# Dark Messiah Online

Two players, one campaign. Can both players pick up tomorrow with their own equipment, abilities and progress? We're building a Linux launcher, a private relay and a shared save archive to test that idea in *Dark Messiah of Might and Magic*. The existing [wiltOS mods](CREDITS.md) provide the co-op gameplay.

> **Can we play yet?** No complete two-player session has been verified. This is an experimental source build. Try the [Windows guest installer alpha](https://github.com/schwabischetechnik/dark-messiah-online/releases/tag/v0.3.0-alpha.1) for the network test. There is no hosted game service. Back up your game and saves before testing.

## Choose a starting point

| Your role | First step |
| --- | --- |
| Windows guest | [Follow the checklist](WINDOWS.md) or [read it in German](WINDOWS-GAST.md). Get a personal invitation directly from your host. |
| Linux host | [Prepare the test copy](QUICKSTART.md). Each player needs their own game and matching mods. |
| Relay operator | [Set up a private relay](QUICKSTART.md#relay) or use the [offline network lab](server/README.md). |
| Developer | [Run the tests without Steam](CONTRIBUTING.md) or [pick a task](https://github.com/schwabischetechnik/dark-messiah-online/issues). |

## Launcher tour

The German interface runs in GTK and WebKitGTK. These captures use the implemented web interface in Chromium with simulated state. Select any picture to enlarge it.

| Start | Session | Save archive |
| --- | --- | --- |
| [![Home screen](docs/assets/screens/start.webp)](docs/assets/screens/start.webp) | [![Host or join](docs/assets/screens/party.webp)](docs/assets/screens/party.webp) | [![Save list](docs/assets/screens/saves.webp)](docs/assets/screens/saves.webp) |
| Relay | Installation | Preferences |
| [![Connection test](docs/assets/screens/relay.webp)](docs/assets/screens/relay.webp) | [![Check installation](docs/assets/screens/setup.webp)](docs/assets/screens/setup.webp) | [![Preferences](docs/assets/screens/prefs.webp)](docs/assets/screens/prefs.webp) |

[Open all seven views](https://schwabischetechnik.github.io/dark-messiah-online/#gallery) · [Original design studies](entwurf/MASKEN.md)

## What works today?

| Component | Evidence | Still to prove |
| --- | --- | --- |
| Linux host | Launcher navigation, isolated library, Steam sign-in screen | Load a map with both mods via Steam |
| Relay | Two isolated Linux clients, real IPv6 and IPv4 endpoints, UDP echo and filtered control port | Connect a Windows PC from a separate network |
| Save archive | Synthetic two-slot save transferred byte for byte with mutual TLS | Capture a live save and restore both players |
| Windows guest | Installer, UI start, synthetic TLS transfer and mod copy on Windows Server 2022 | Live tunnel, game join and resume |

## How a session works

```mermaid
flowchart LR
  H["Linux host · game + save"] <-->|WireGuard| R["Your relay"]
  R <-->|WireGuard| G["Windows guest"]
  H -.->|Direct LAN option| G
```

The host runs the game. A relay forwards traffic between two peers and can see the game packets. Save transfers have an additional end-to-end TLS layer. No save archive is stored on the relay.

```mermaid
flowchart LR
  A[New save] --> B{Slots 1 and 2?}
  B -->|Yes| C[Host archive]
  B -->|No| D[Skip]
  C -->|Guest requests missing versions| E[Verify digest]
  E --> F[Guest archive]
  F --> G[Confirm receipt]
```

The host remains responsible for loading a save. Roles stay fixed. A matching file digest proves the transfer only. [Test criteria and milestones](ROADMAP.md)

## Help and ownership

[FAQ and recovery](SUPPORT.md) · [Report a vulnerability privately](SECURITY.md) · [Changes](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Credits and third-party rights](CREDITS.md)

Independent fan project. Original code and documentation use the [MIT license](LICENSE). Game assets, mods, private credentials and saves are not distributed here.
