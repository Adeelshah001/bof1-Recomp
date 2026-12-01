#!/usr/bin/env python3
"""Trace #9: resolve literal-pool references in the fx library disassembly."""
import re, struct

ROM = open('/home/hatch/workspace/bof-drive-assessment/roms/bof1_improved_usa.gba', 'rb').read()
B = 0x08000000
def u32(a): return struct.unpack_from('<I', ROM, a - B)[0]

lines = open('/home/hatch/workspace/bof-drive-assessment/tools/trace9/fxlib_dis.txt').read().splitlines()
pat = re.compile(r'^\s*([0-9a-f]+):\t[0-9a-f ]+\tldr\s+r\d+, \[pc, #\d+\]\s+@ \(0x([0-9a-f]+)\)')
for ln in lines:
    m = pat.match(ln)
    if not m: continue
    insn, pool = int(m.group(1), 16), int(m.group(2), 16)
    v = u32(pool)
    if 0x02000000 <= v < 0x02040000 or 0x03000000 <= v < 0x03008000 or v in (0x05000000, 0x05000100):
        print(f'insn 0x{insn:08x} pool 0x{pool:08x} -> 0x{v:08x}')
