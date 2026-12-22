# Roadmap · Entwicklungsplan

These are targets, not published releases or dates. [Milestones](https://github.com/schwabischetechnik/dark-messiah-online/milestones) track the live work. Die Versionen beschreiben Ziele. Die erste gemeinsame Spielpartie steht noch aus.

| Target | Evidence required · Nachweis | Work |
| --- | --- | --- |
| 0.3 | Two clients occupy the same map over separate Internet connections · Gemeinsame Karte | [Steam](https://github.com/schwabischetechnik/dark-messiah-online/issues/1) → [Windows](https://github.com/schwabischetechnik/dark-messiah-online/issues/2) → [Join](https://github.com/schwabischetechnik/dark-messiah-online/issues/3) |
| 0.4 | Identical archives and two restored characters after a restart · Beide Figuren wiederhergestellt | [Save](https://github.com/schwabischetechnik/dark-messiah-online/issues/4) → [Resume](https://github.com/schwabischetechnik/dark-messiah-online/issues/5) |
| 0.5 | Both players cross level boundaries and recover from interruptions · Kartenwechsel | [Transitions](https://github.com/schwabischetechnik/dark-messiah-online/issues/6) |
| 0.6 | A clean Windows PC can join from the GUI · Windows-Launcher | [Windows](https://github.com/schwabischetechnik/dark-messiah-online/issues/7) |
| 0.7 | A new pair can install, test and remove a verified build · Geführte Einrichtung | [Setup](https://github.com/schwabischetechnik/dark-messiah-online/issues/8) → [Packaging](https://github.com/schwabischetechnik/dark-messiah-online/issues/9) |
| 0.8 | Player identities survive a role swap · Hostwechsel | [Migration](https://github.com/schwabischetechnik/dark-messiah-online/issues/10) |
| 0.9 | Independent testers can reproduce the full workflow · Öffentliche Beta | [Beta](https://github.com/schwabischetechnik/dark-messiah-online/issues/11) |
| 1.0 | A documented campaign from start to finish · Vollständiger Durchlauf | [Playthrough](https://github.com/schwabischetechnik/dark-messiah-online/issues/12) |

## Test sequence

1. Record OS, Python, Proton, mod versions and commit. Use test saves only.
2. Run the separate network check. Verify the isolated host and guest roles.
3. Record map name, occupied player slots and connection duration. Capture each player's equipment, position and abilities in plain text.
4. Save, compare the two archive digests and retain both originals. Restart both clients with roles unchanged.
5. Check every recorded property against the restored world. Record differences even if loading succeeded. [Submit a redacted report](https://github.com/schwabischetechnik/dark-messiah-online/issues/new/choose).
