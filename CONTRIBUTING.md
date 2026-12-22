# Contributing

English and German contributions are welcome. Start with the [Windows checklist review](https://github.com/schwabischetechnik/dark-messiah-online/issues/13), [milestones](ROADMAP.md) or [discussions](https://github.com/schwabischetechnik/dark-messiah-online/discussions).

## Reproduce the checks

Use a fresh clone with Python 3.11–3.13, OpenSSL 3, Node 22 and Git. From the repository root on Linux:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -B -m unittest discover -s werkzeuge -p 'test_*.py'
python -B tools/guest-smoke.py
python tools/check-public.py
npm ci --ignore-scripts
npx playwright install chromium
OUT="$(mktemp -d)" npm test
npm run test:site
```

Install any missing Chromium system dependencies using your distribution's packages. The suite uses synthetic data. No Steam account, tunnel or game installation is required. `tools/guest-smoke.py` tests duplicate protection and a synthetic save on the local filesystem. It also runs on Windows CI. The optional [relay lab](server/README.md) needs additional Linux network tools. Never use live team profiles in CI.

## Where to work

| Area | Entry points |
| --- | --- |
| Desktop | `dark-messiah-online`, `werkzeuge/fenster.py`, `oberflaeche/` |
| Launcher and test copy | `werkzeuge/launcher.py`, `werkzeuge/testkopie.py` |
| Save parsing and exchange | `werkzeuge/spielstand.py`, `werkzeuge/duosync.py` |
| Network and isolation | `server/`, `werkzeuge/steamclient.py` |
| Public site | `docs/index.html`, `docs/de.html`, `docs/site.css`, `docs/gallery.js` |

GitHub Pages serves docs/ directly. Keep both language versions in sync. Preview with `python3 -m http.server 8000 --bind 127.0.0.1 --directory docs`. Use `node tools/brand.cjs` to rebuild identity exports from the tracked vector art and landscape. Check changes before committing generated files.

## Pull requests

1. Work on a topic branch. Keep changes focused and link the relevant issue.
2. Add regression tests and update both language entry points where relevant. Identify simulations and actual playtests separately.
3. Review the staged diff and file list. Run the public-file check before pushing. Use dummy data only. Do not contribute proprietary assets, credentials or bypasses of Steam protections.
4. Submit code you have permission to share under the [project terms](CREDITS.md). Follow the [community rules](CODE_OF_CONDUCT.md).

## Release checklist

Before tagging a build, check the [milestone criteria](ROADMAP.md), run fresh host and guest tests and document the supported versions. Build from a reviewed list of tracked files in a clean clone. Exclude private archives, credentials, games and mods. Inspect the unpacked artifacts, generate SHA-256 checksums, include dependency notices and document recovery. Mark experimental packages as prereleases. Never publish a generated team ZIP.
