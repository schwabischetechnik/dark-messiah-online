"""Export a data-only guest invitation locally. Never include it in releases."""
import os
from pathlib import Path
import zipfile


def build(root):
    guest = root / 'duosync/gast'
    entries = [guest / name for name in ('eigen.pem', 'partner.pem', 'privat.key')]
    entries.append(root / 'zugang/dmgast.conf')
    for file in entries:
        if not file.is_file() or file.resolve() != file or not 0 < file.stat().st_size <= 16384:
            raise ValueError(f'Invalid input: {file.name}')
    target = root / 'Dark-Messiah-Einladung.dmo'
    with target.open('xb') as output:
        with zipfile.ZipFile(output, 'w') as archive:
            for file in entries:
                archive.write(file, file.name)
    with zipfile.ZipFile(target) as archive:
        if archive.testzip() or archive.namelist() != [f.name for f in entries]:
            raise ValueError('Invitation verification failed')
    return target


if __name__ == '__main__':
    os.umask(0o077)
    print(build(Path(__file__).resolve().parents[1] / 'privat'))
