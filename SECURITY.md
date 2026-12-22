# Security policy · Sicherheit

Only the current main branch is maintained. Experimental software may lose data. Use a disposable test copy and separate backups.

[Report a vulnerability privately](https://github.com/schwabischetechnik/dark-messiah-online/security/advisories/new). Include the affected commit, expected behavior, impact and minimal reproduction with dummy data. Do not post private information in issues or discussions.

**Never attach** Steam credentials, QR codes, raw logs, IP addresses, saves, private profiles, certificates, keys or guest archives. Bei Sicherheitsproblemen bitte eine vertrauliche Meldung über den obigen Link einreichen. Keine Zugangsdaten, Spielstände oder vollständigen Protokolle anhängen.

## Trust boundaries

- Run only scripts from a source you trust. WireGuard configuration may contain privileged commands. Review profiles before importing them.
- The guest ZIP is unencrypted and contains a private tunnel key and a TLS key. Transfer it directly through a confidential channel. The guest can receive the entire paired archive. Use separate credentials and archives for each team.
- A tunnel authenticates peers. It cannot certify game software or prevent a trusted peer from saving a file. Limit access to the intended pair and keep game ports off the public Internet.
- The host and relay terminate WireGuard. Archive exchange also uses mutual TLS. The isolated Steam session still has Internet access and may sync cloud data.

## If a device or ZIP is lost

Stop both archive clients. Revoke the affected peer on the relay and persist that change. If both client profiles may be exposed, retire both. Preserve private backups offline. Generate fresh credentials in a new protected location and replace the old TLS pair on both PCs. Rebuild the guest package, verify the old peer is rejected and rerun the paired network test. Never paste replacement keys into a GitHub report.
