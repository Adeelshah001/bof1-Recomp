#!/usr/bin/env python3
"""Trace #8: for each BL call site to 0x08072CC4, dump the preceding
window so we can classify how r0 (the u16 battle arg) is produced."""
import struct, subprocess
ROM = open('/home/hatch/workspace/bof-drive-assessment/roms/bof1_improved_usa.gba','rb').read()
B = 0x08000000
OBJDUMP = '/home/hatch/workspace/mmbcc-decomp/tools/host/sysroot/usr/bin/arm-none-eabi-objdump'
target = 0x08072CC4
sites = []
for off in range(0, len(ROM)-4, 2):
    h1, h2 = struct.unpack_from('<HH', ROM, off)
    if (h1 & 0xF800) == 0xF000 and (h2 & 0xF800) == 0xF800:
        pc = B + off + 4
        imm = ((h1 & 0x7FF) << 12) | ((h2 & 0x7FF) << 1)
        if imm & 0x400000: imm -= 0x800000
        if pc + imm == target: sites.append(B + off)

def dis(start, stop):
    out = subprocess.run([OBJDUMP, '-D', '-b', 'binary', '-m', 'arm',
                          '-Mforce-thumb', '--adjust-vma=0x08000000',
                          f'--start-address={start}', f'--stop-address={stop}',
                          '/home/hatch/workspace/bof-drive-assessment/roms/bof1_improved_usa.gba'],
                         capture_output=True, text=True).stdout
    lines = []
    for l in out.splitlines():
        if '\t' in l:
            parts = l.split('\t')
            lines.append((parts[0].strip().rstrip(':'), ' '.join(parts[2:])))
    return lines

import sys
which = [int(x, 16) for x in sys.argv[1:]] if len(sys.argv) > 1 else sites
for s in which:
    print(f'===== BL site {s:#010x} =====')
    for addr, txt in dis(s - 0x40, s + 4):
        mark = ' <== BL' if int(addr, 16) == s else ''
        print(f'  {addr}: {txt}{mark}')
