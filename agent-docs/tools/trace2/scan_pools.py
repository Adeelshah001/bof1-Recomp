#!/usr/bin/env python3
"""Find aligned literal-pool words equal to target values in the USA ROM."""
import struct, sys
ROM = open('/home/hatch/workspace/bof-drive-assessment/roms/bof1_improved_usa.gba','rb').read()
BASE = 0x08000000
for t in [int(x, 16) for x in sys.argv[1:]]:
    hits = []
    for off in range(0, len(ROM) - 4, 4):
        if struct.unpack_from('<I', ROM, off)[0] == t:
            hits.append(BASE + off)
    # also 2-byte-aligned (pools after odd halfword counts)
    hits2 = []
    for off in range(2, len(ROM) - 4, 4):
        if struct.unpack_from('<I', ROM, off)[0] == t:
            hits2.append(BASE + off)
    print(f"0x{t:08X}: aligned {[hex(a) for a in hits]}")
    if hits2: print(f"          +2-aligned {[hex(a) for a in hits2]}")
