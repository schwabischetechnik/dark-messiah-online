# /// script
# dependencies = ["unicorn==2.1.4", "pefile==2024.8.26"]
# ///
"""IsValidSave mit simuliertem Listenserver und echtem Engine-Code."""
from struct import pack
import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ESP, UC_X86_REG_EIP
from testkopie import DEST, GAME, duo_engine, require


def check(binary, slots, alive, active):
    pe = pefile.PE(data=binary, fast_load=True)
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    base = pe.OPTIONAL_HEADER.ImageBase
    cpu.mem_map(base, pe.OPTIONAL_HEADER.SizeOfImage)
    cpu.mem_write(base, pe.get_memory_mapped_image())
    cpu.mem_map(0x10000, 0x10000)

    def put(addr, value):
        cpu.mem_write(addr, pack('<I', value))

    # Listenserver, gültiger Spielzustand und ein verbundener Client an Index 0.
    put(0x203fee14, 1)
    put(0x2068f66c, 2)
    put(0x203b7348, 6 if active else 0)
    put(0x2068f760, slots)
    put(0x2068f778, 1)
    put(0x2039918c, 0x11000)
    put(0x11000, 0x11100)
    put(0x11114, 0x11200)
    cpu.mem_write(0x11200, bytes.fromhex('31 c0 c3'))
    # Externe Client- und Spielerabfragen im Emulator ersetzen.
    cpu.mem_write(0x2000d430, bytes.fromhex('b8 00 20 01 00 c2 04 00'))
    put(0x12000, 0x12100)
    put(0x12180, 0x12200)
    cpu.mem_write(0x12200, bytes.fromhex('b8 01 00 00 00 c3'))
    put(0x2068f76c, 0x13000)
    put(0x13000, 0x12000)
    put(0x206d2d40, 0x14000)
    put(0x14000, 0x14100)
    put(0x1412c, 0x14200)
    cpu.mem_write(0x14200, bytes.fromhex('b8 00 50 01 00 c2 04 00'))
    put(0x15004, int(not alive))
    put(0x1f000, 0x18000)
    cpu.reg_write(UC_X86_REG_ESP, 0x1f000)
    cpu.emu_start(0x200d63d0, 0x18000, count=200)
    require(cpu.reg_read(UC_X86_REG_EIP) == 0x18000, 'Prüfung nicht beendet')
    return cpu.reg_read(UC_X86_REG_EAX) & 255


def main():
    original = (GAME/'bin/engine.dll').read_bytes()
    copy = (DEST/'bin/engine.dll').read_bytes()
    require(copy == duo_engine(original), 'Testkopie stimmt nicht überein')
    for slots, alive, active, expected in [
        (1, True, True, (1, 1)), (2, True, True, (0, 1)),
        (3, True, True, (0, 0)), (2, False, True, (0, 0)),
        (2, True, False, (0, 0)), (1, False, True, (0, 0)),
    ]:
        values = tuple(check(b, slots, alive, active) for b in (original, copy))
        print(slots, alive, active, values)
        require(values == expected, 'Unerwartetes Ergebnis')


if __name__ == '__main__':
    main()
