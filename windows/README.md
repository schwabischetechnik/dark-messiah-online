# Windows guest alpha

The guest app uses Tk, the existing Python guest protocol, PyInstaller in directory mode and Inno Setup. It installs per user. No game, credentials or mods are embedded. The signed status of other tools does not imply this experimental installer is signed.

## Host preparation

After creating the WireGuard and TLS pairs in [the host guide](../QUICKSTART.md), run `python3 -B windows/invitation.py` from the repository root. This creates a personal, unencrypted `privat/Dark-Messiah-Einladung.dmo` with exactly four files. Transfer it directly through a confidential channel. The assistant also accepts the existing personal ZIP, ignoring all scripts. Neither file belongs in issues, Git or release assets.

## Build and verification

On a disposable Windows x64 runner with Python 3.13, OpenSSL 3 and Inno Setup 6 installed, run `python windows/test_guest.py -v` and `./windows/build.ps1`. The latter installs packaging dependencies, builds, silently installs, runs the actual GUI smoke test and uninstalls. Do not use the build script on your gaming PC. GitHub Actions also fetches the three immutable upstream revisions listed in guest.py for a synthetic copy test. It never starts their binaries.

The assistant validates whole-archive hashes before extraction and checks launcher and mod binaries and both mod versions after extraction. An upstream repack may require renewed review even at the same commit. Never bypass these checks.

## Data lifetime

Program files live under %LOCALAPPDATA%/Programs/DarkMessiahOnline. The uninstaller deliberately retains %LOCALAPPDATA%/DarkMessiahOnlineData. This contains Zugang (credentials and staende), Partie/Sicherung (backup) and Partie/Spiel (modded copy). Treat the entire folder as private. WireGuard manages its own separate imported profile. Revoke the peer before retiring a device. Never overwrite another team's archive. [Troubleshooting](../SUPPORT.md)
