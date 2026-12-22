# /// script
# dependencies = ["unicorn==2.1.4", "pefile==2024.8.26"]
# ///
"""Isolierter x86-Test. Keine DLL wird vom Betriebssystem geladen."""
from hashlib import sha256
import argparse
from pathlib import Path
from struct import pack, unpack
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_ESP, UC_X86_REG_EIP
import pefile
from spielstand import GAME, players, require

# Restore, gpGlobals, engine, CreatePlayerForEdict, SetHandle, GetHandle,
# RestoreEntity, Registrierung nach Restore, allgemeine Entitätserzeugung
MODULES = [
    ('dm_coop/bin/dmcoop_server.dll',
     '4d94721adae27a38e63be16b48e5e8c5e0944d3b4c6fa2e8eeb1b14b7d8c3209',
     (0x101442a0, 0x10cce35c, 0x10cce370, 0x100876e0, 0x10028750,
      0x10024d60, 0x101446e0, 0x1003ac80, 0x100bea90)),
    ('advanced_sdk/bin/server_sdk.dll',
     'cec5327a05f7a461ba34784d267877797301ab844c91f5a927a73aad68290b9d',
     (0x222198b0, 0x22b88034, 0x22b88048, 0x226fceb0, 0x22048140,
      0x22044d30, 0x22219cf0, 0x224548c0, 0x2266d310))
]


def run(pe, addresses, rows, enabled, present, max_clients=2, late=False):
    entry, globals_ptr, engine, create, assign, get, restore, register, generic = addresses
    require(len(rows) in (1, 2) and all(r[0] in (1, 2) for r in rows), 'Nur Slots 1 und 2')
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    base = pe.OPTIONAL_HEADER.ImageBase
    cpu.mem_map(base, pe.OPTIONAL_HEADER.SizeOfImage)
    cpu.mem_write(base, pe.get_memory_mapped_image())
    cpu.mem_map(0x10000, 0x20000)

    def put(addr, value):
        cpu.mem_write(addr, pack('<I', value))

    def read(addr):
        return unpack('<I', cpu.mem_read(addr, 4))[0]

    # Zwei Schnittstellen mit simulierten Methoden, SAVE_RESTORE_DATA und ETABLE.
    put(globals_ptr, 0x11000)
    put(0x11014, max_clients)
    put(engine, 0x12000)
    put(0x12000, 0x12100)
    put(0x1215c, 0x19000)
    put(0x12158, 0x19010)
    put(0x13000, 0x13100)
    put(0x13194, 0x19020)
    put(0x13104, 0x19030)
    put(0x1455c, len(rows))
    put(0x14560, 0x15000)
    cpu.mem_write(0x16000, b'player\0')
    for i, (slot, size, flags, location) in enumerate(rows):
        record = 0x15000 + i*56
        for offset, value in [(4, slot), (20, location), (24, size),
                              (28, flags), (32, 0x16000)]:
            put(record + offset, value)
    created, restored, fallback = [], [], []
    positions = []
    edicts = {s: 0x20000+s*256 for s in present}
    objects = {edict: 0x21000+s*4096 for s, edict in edicts.items()}

    def stub(cpu, address, size, data):
        sp = cpu.reg_read(UC_X86_REG_ESP)
        this = cpu.reg_read(UC_X86_REG_ECX)
        a, b = read(sp+4), read(sp+8)
        result = cleanup = 0
        if address == 0x19000:
            result, cleanup = edicts.get(a, 0), 4
        elif address == 0x19010:
            result, cleanup = (a-0x20000)//256, 4
        elif address == 0x19020:
            result = 0x14000
        elif address == 0x19030:
            # Erst beim Lesen der Daten in Durchlauf zwei wird der Gastplatz verfügbar.
            if late and not positions:
                edicts[2] = 0x20200
                objects[edicts[2]] = 0x23000
            positions.append(a)
            cleanup = 4
        elif address == generic:
            # Der Aufruf kennt nur den Klassennamen und -1, keinen Spielerplatz.
            # Rückgabe NULL simuliert eine erfolglose allgemeine Erzeugung.
            require(a == 0x16000 and b == 0xffffffff, 'Unerwartete allgemeine Erzeugung')
            fallback.append("player")
        elif address == create:
            require(a == 0x16000, 'Falsche Klasse')
            created.append((b-0x20000)//256)
            result = objects[b]
            put(result+0x460, b)
        elif address == assign:
            put(this, a)
            cleanup = 4
        elif address == get:
            result = read(this)
        elif address == restore:
            record = read(sp+12)
            slot = read(record+4)
            require(a == objects[edicts[slot]] and b == 0x13000 and
                    positions[-1] == read(record+20), 'Zuordnung fehlerhaft')
            restored.append(slot)
            cleanup = 12
        elif address != register:
            raise RuntimeError(hex(address))
        cpu.reg_write(UC_X86_REG_EAX, result)
        cpu.reg_write(UC_X86_REG_ESP, sp+4+cleanup)
        cpu.reg_write(UC_X86_REG_EIP, read(sp))

    for addr in [create, generic, assign, get, restore, register, 0x19000, 0x19010, 0x19020, 0x19030]:
        cpu.hook_add(UC_HOOK_CODE, stub, begin=addr, end=addr)
    cpu.reg_write(UC_X86_REG_ECX, 0x17000)
    cpu.reg_write(UC_X86_REG_ESP, 0x2f000)
    put(0x2f000, 0x18000)
    put(0x2f004, 0x13000)
    put(0x2f008, enabled)
    cpu.emu_start(entry, 0x18000, count=10000)
    require(cpu.reg_read(UC_X86_REG_EIP) == 0x18000, 'Kein reguläres Ende')
    if late:
        require(positions and 2 in edicts, 'Später Platz nicht simuliert')
    return created, restored, fallback


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stand', type=Path, help='Duo-SAV nur für Tabellenmetadaten lesen')
    args = parser.parse_args()
    if args.stand:
        level, rows = players(args.stand.read_bytes())
        require([row[0] for row in rows] == [1, 2], 'Duo-Stand erforderlich')
        host, guest = rows
        print('Emulation mit Duo-Metadaten', level)
    else:
        host = players((GAME/'mm/SAVE/mm-001.sav').read_bytes())[1][0]
        guest = (2, host[1], host[2], host[3]+host[1])
        print('Emulation mit synthetischem Gast')
    for name, digest, addresses in MODULES:
        binary = (GAME/'_mods'/name).read_bytes()
        require(sha256(binary).hexdigest() == digest, 'Unbekannte DLL')
        pe = pefile.PE(data=binary, fast_load=True)
        duo = [host, guest]
        for case, rows, enabled, present, limit, expected, fallback in [
            ('beide', duo, 1, [1, 2], 2, [1, 2], []),
            ('umgekehrt', [guest, host], 1, [1, 2], 2, [2, 1], []),
            ('Gast fehlt', duo, 1, [1], 2, [1], []),
            ('deaktiviert', duo, 0, [1, 2], 2, [], []),
            ('Einzelstand', [host], 1, [1, 2], 2, [1], []),
            ('Host fehlt', duo, 1, [2], 2, [2], []),
            ('leer', duo, 1, [], 2, [], []),
            ('später Gast', duo, 1, [1], 2, [1], []),
            ('Limit 1', duo, 1, [1], 1, [1], ['player']),
            ('Limit 1 trotz Gastplatz', duo, 1, [1, 2], 1, [1], ['player']),
        ]:
            result = run(pe, addresses, rows, enabled, present, limit, case == 'später Gast')
            require(result == (expected, expected, fallback), f'{case}: {result}')
            print(name, case, 'Spieleraufbau, Restore, allgemeine Erzeugung', result)


if __name__ == '__main__':
    main()
