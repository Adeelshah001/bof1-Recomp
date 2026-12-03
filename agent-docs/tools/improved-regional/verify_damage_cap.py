"""Private isolated instruction-level A/B for the Improved physical-damage clamp."""
from pathlib import Path
import struct
import sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP
from audit_improved import HASHES, load

# Function start, clamp literal, battle scratch pointer literal.
ABFE = (0x840F0, 0x84114, 0x84110)
ABFX = (0xE8520, 0xE8594, 0xE8590)
ABFJ = (0x83FFC, 0x84020, 0x8401C)
ROM = 0x08000000
RAM = 0x03000000
RETURN = RAM + 0x100
CASES = (0, 1, 998, 999, 1000, 1200, 32767, 65534, 65535)

def read32(rom, off):
    return struct.unpack_from('<I', rom, off)[0]

def run(rom, loc, value):
    entry, limit, pointer = loc
    scratch = read32(rom, pointer)
    assert RAM < scratch < RAM+0x7F00
    m = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
    m.mem_map(ROM, len(rom))
    first = entry & ~0xFFF
    m.mem_write(ROM+first, rom[first:(limit+0x1000)&~0xFFF])
    m.mem_map(RAM, 0x8000)
    m.mem_write(scratch+0x40, struct.pack('<H',value))
    m.mem_write(scratch+0x48, b'\xA5')
    m.mem_write(scratch+0x74, b'\xB6\xC7')
    m.reg_write(UC_ARM_REG_SP, RAM+0x200)
    m.reg_write(UC_ARM_REG_LR, RETURN|1)
    m.emu_start((ROM+entry)|1, RETURN, count=200)
    return (int.from_bytes(m.mem_read(scratch+0x40,2),'little'),
            int.from_bytes(m.mem_read(scratch+0x74,2),'little'),
            int(m.mem_read(scratch+0x48,1)[0]))

def change_clamp(rom, loc, value):
    _, at, _ = loc
    assert read32(rom, at) == 999
    return rom[:at] + struct.pack('<I',value) + rom[at+4:]

def main():
    paths = [Path(s) for s in sys.argv[1:]]
    us, improved, eu, jp = [load(p,h) for p,h in zip(paths, HASHES,strict=True)]
    improved_limit = read32(improved, ABFE[1])
    assert improved_limit == 65535
    for k, loc, stock, mod in [
        ('USA',ABFE,us,improved),
        ('EU',ABFX,eu,change_clamp(eu,ABFX,improved_limit)),
        ('JP',ABFJ,jp,change_clamp(jp,ABFJ,improved_limit))]:
        for value in CASES:
            expected = min(999,value)
            assert run(stock,loc,value) == (expected,expected,0)
            assert run(mod,loc,value) == (value,value,0)
        print(f'{k}: {len(CASES)} stock and {len(CASES)} Improved boundary cases passed; 1200 → 999/1200')

if __name__ == '__main__':
    main()
