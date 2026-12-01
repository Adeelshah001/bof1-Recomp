#!/usr/bin/env python3
"""Trace #8 Q1: classify how r0 is produced at each BL->0x08072CC4 site,
resolving literal-pool values."""
import struct, subprocess, re
ROM = open('/home/hatch/workspace/bof-drive-assessment/roms/bof1_improved_usa.gba','rb').read()
B = 0x08000000
OBJDUMP = '/home/hatch/workspace/mmbcc-decomp/tools/host/sysroot/usr/bin/arm-none-eabi-objdump'
def u32(a): return struct.unpack_from('<I', ROM, a-B)[0]
target = 0x08072CC4
sites = []
for off in range(0, len(ROM)-4, 2):
    h1, h2 = struct.unpack_from('<HH', ROM, off)
    if (h1 & 0xF800)==0xF000 and (h2 & 0xF800)==0xF800:
        pc = B+off+4
        imm = ((h1 & 0x7FF)<<12) | ((h2 & 0x7FF)<<1)
        if imm & 0x400000: imm -= 0x800000
        if pc+imm == target: sites.append(B+off)

def dis(start, stop):
    out = subprocess.run([OBJDUMP, '-D', '-b', 'binary', '-m', 'arm',
                          '-Mforce-thumb', '--adjust-vma=0x08000000',
                          f'--start-address={start}', f'--stop-address={stop}',
                          '/home/hatch/workspace/bof-drive-assessment/roms/bof1_improved_usa.gba'],
                         capture_output=True, text=True).stdout
    ins = []
    for l in out.splitlines():
        if '\t' in l:
            p = l.split('\t')
            try: addr = int(p[0].strip().rstrip(':'), 16)
            except ValueError: continue
            ins.append((addr, ' '.join(p[2:])))
    return ins

for s in sites:
    ins = dis(s-0x30, s)
    # last few instructions that touch r0 (as dest) before the BL
    tail = ins[-8:]
    desc = []
    for addr, txt in tail:
        m = re.search(r'@ \((0x[0-9a-f]+)\)', txt)
        if m: txt += f'  ; pool={u32(int(m.group(1),16)):#010x}'
        desc.append(f'{addr:#x}:{txt}')
    print(f'--- site {s:#010x}')
    for d in desc: print('   ', d)
