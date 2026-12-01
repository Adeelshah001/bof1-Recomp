#!/usr/bin/env python3
"""Scan the Improved USA ROM for calls/references to target addresses.

Finds:
- Thumb BL (two-halfword) instructions whose target == target
- ARM BL instructions whose target == target
- Aligned literal words equal to target (function-pointer / pool refs)
ROM is loaded at 0x08000000; file offset == addr - 0x08000000.
"""
import struct, sys

ROM = open('/home/hatch/workspace/bof-drive-assessment/roms/bof1_improved_usa.gba','rb').read()
BASE = 0x08000000

def scan(target):
    thumb_bl = []
    arm_bl = []
    words = []
    n = len(ROM)
    # Thumb BL scan (2-byte aligned)
    for off in range(0, n - 4, 2):
        hw1 = ROM[off] | (ROM[off+1] << 8)
        if (hw1 & 0xF800) == 0xF000:
            hw2 = ROM[off+2] | (ROM[off+3] << 8)
            if (hw2 & 0xF800) == 0xF800:
                imm = ((hw1 & 0x7FF) << 11) | (hw2 & 0x7FF)
                if imm & 0x200000:
                    imm -= 0x400000
                tgt = BASE + off + 4 + (imm << 1)
                if tgt == target:
                    thumb_bl.append(BASE + off)
    # ARM BL scan (4-byte aligned)
    for off in range(0, n - 4, 4):
        w = struct.unpack_from('<I', ROM, off)[0]
        if (w & 0x0F000000) == 0x0B000000:
            imm = w & 0xFFFFFF
            if imm & 0x800000:
                imm -= 0x1000000
            tgt = BASE + off + 8 + (imm << 2)
            if tgt == target:
                arm_bl.append(BASE + off)
    # literal word refs (4-byte aligned and 2-byte aligned pools)
    for off in range(0, n - 4, 2):
        w = struct.unpack_from('<I', ROM, off)[0]
        if w == target:
            words.append(BASE + off)
    return thumb_bl, arm_bl, words

for t in [int(x, 16) for x in sys.argv[1:]]:
    tb, ab, w = scan(t)
    print(f"== target 0x{t:08X}")
    print("  Thumb BL callers:", [f"0x{a:08X}" for a in tb])
    print("  ARM   BL callers:", [f"0x{a:08X}" for a in ab])
    print("  Literal words   :", [f"0x{a:08X}" for a in w])
