#!/usr/bin/env python3
"""Scan USA ROM for Thumb BL callers of a target and literal-pool refs to an address."""
import struct, sys
rom = open('/home/hatch/workspace/bof-drive-assessment/roms/bof1_improved_usa.gba','rb').read()
BASE = 0x08000000
def bl_targets():
    """yield (site_addr, target) for every Thumb BL in ROM"""
    for off in range(0, len(rom)-4, 2):
        hw1, hw2 = struct.unpack_from('<HH', rom, off)
        if (hw1 & 0xF800) == 0xF000 and (hw2 & 0xF800) == 0xF800:
            imm10 = hw1 & 0x7FF; imm11 = hw2 & 0x7FF
            s = (hw1 >> 10) & 1
            j1 = (hw2 >> 13) & 1; j2 = (hw2 >> 14) & 1
            i1 = 1 - (j1 ^ s); i2 = 1 - (j2 ^ s)
            imm = (s << 24) | (i1 << 23) | (i2 << 22) | (imm10 << 12) | (imm11 << 1)
            if imm & (1 << 24): imm -= (1 << 25)
            yield BASE + off, BASE + off + 4 + imm
if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'callers':
        tgt = int(sys.argv[2], 16)
        print(' '.join(hex(s) for s, t in bl_targets() if t == tgt))
    elif mode == 'pool':
        val = int(sys.argv[2], 16)
        hits = []
        for off in range(0, len(rom)-4, 4):
            if struct.unpack_from('<I', rom, off)[0] == val:
                hits.append(hex(BASE+off))
        print(' '.join(hits))
