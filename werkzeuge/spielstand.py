"""Dark Messiah JSAV 115. Nur lesender Test der aktiven Karte."""
from pathlib import Path
from struct import unpack_from, pack
import argparse
import struct

GAME = Path.home()/".steam/debian-installation/steamapps/common/Dark Messiah Might and Magic Single Player"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(data, pos, names, count):
    result = {}
    for _ in range(count):
        size, key = unpack_from('<HH', data, pos)
        pos += 4
        require(key < len(names) and pos + size <= len(data), 'Ungültiges Feld')
        require(names[key] not in result, 'Doppeltes Feld')
        result[names[key]] = data[pos:pos+size]
        pos += size
    return result


def players(data):
    magic, version, header, count, length = unpack_from('<4s4I', data)
    require((magic, version) == (b'JSAV', 115), 'Unbekanntes Format')
    names = data[20:20+length].split(b'\0')
    pos = 20 + length
    info = fields(data, pos+8, names, unpack_from('<I', data, pos+4)[0])
    level = info[b'mapName'].split(b'\0')[0].lower()
    pos += header
    active = None
    while pos < len(data):
        name, size = unpack_from('<260sI', data, pos)
        pos += 264
        require(pos + size <= len(data), 'Datei abgeschnitten')
        if name.split(b'\0')[0].lower() == level+b'.hl1':
            require(active is None, 'Doppelte Karte')
            active = data[pos:pos+size]
        pos += size
    require(active is not None, 'Aktive Karte fehlt')
    magic, version, length, count, header, body = unpack_from('<4s5I', active)
    require((magic, version) == (b'VALV', 115), 'Unbekannter Kartenblock')
    names = active[24:24+length].split(b'\0')
    require(len(names) == count+1, 'Tokenliste beschädigt')
    start = 24+length
    require(start+header+body <= len(active), 'Kartendaten fehlen')
    table = active[start:start+header]
    marker = pack('<HH', 4, names.index(b'ETABLE'))
    result = []
    pos = table.index(marker)
    while table.startswith(marker, pos):
        n = unpack_from('<I', table, pos+4)[0]
        record = fields(table, pos+8, names, n)
        pos += 8 + sum(4+len(v) for v in record.values())
        if record.get(b'classname') != b'player\0':
            continue
        def number(key):
            return unpack_from('<I', record.get(key, bytes(4)))[0]
        flags = number(b'flags')
        size = number(b'size')
        location = number(b'location')
        slot = number(b'edictindex')
        require(flags & 0xc0000000 == 0x80000000 and size and
                0 < slot < 256 and location+size <= header+body, 'Spielerdaten ungültig')
        result.append((slot, size, flags, location))
    require(result, 'Keine Spieler gefunden')
    require(len({row[0] for row in result}) == len(result), 'Doppelter Spielerplatz')
    end = 0
    for _, size, _, location in sorted(result, key=lambda row: row[3]):
        require(location >= end, 'Überlappende Spielerblöcke')
        end = location + size
    return level.decode(), sorted(result)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('files', nargs='+', type=Path)
    parser.add_argument('--duo', action='store_true', help='Genau Slots 1 und 2 verlangen')
    args = parser.parse_args()
    failed = False
    for path in args.files:
        try:
            level, rows = players(path.read_bytes())
            print(path.name, level, [(s, n) for s, n, _, _ in rows])
            if args.duo:
                require([r[0] for r in rows] == [1, 2], 'Kein vollständiges Duo')
        except (ValueError, KeyError, OSError, struct.error) as exc:
            print(path.name, exc)
            failed = True
    raise SystemExit(int(failed))
