#!/usr/bin/env python3
"""Trace #8: second validation from the saved dark battle state."""
import sys
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace7')
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace8')
from tcp_drive import Client
import pairing as P
from render_looks import render, assemble

c = Client(8943)
print(c.call(cmd='ping'), flush=True)
c.call(cmd='savestate_load', path='/home/hatch/workspace/bof-drive-assessment/tools/states/bof1r_dark_battle.state')
c.run(30)
io = c.io()
print('dispcnt:', hex(io['dispcnt']), flush=True)
iw = bytes.fromhex(c.call(cmd='read_iwram', addr=0x2480, len=16)['data'])
import struct
print('MAP_ID:', struct.unpack_from('<H', iw, 4)[0], flush=True)

def dump(cmd, addr, n):
    out = b''
    while len(out) < n:
        out += bytes.fromhex(c.call(cmd=cmd, addr=addr + len(out), len=min(0x2000, n - len(out)))['data'])
    return out

pal = dump('read_pal', 0, 512)
vram = dump('read_vram', 0, 0x10000)
open('/home/hatch/workspace/bof-drive-assessment/tools/trace8/dark_pal.bin', 'wb').write(pal)
open('/home/hatch/workspace/bof-drive-assessment/tools/trace8/dark_vram.bin', 'wb').write(vram)
hits = [b for b in range(256)
        if P.palette_shadow([P.pal_B(0), P.pal_A(b)])[0x60:0xC0] == pal[0x60:0xC0]]
print('bytes matching banks 3-5:', hits, flush=True)
for b in hits:
    mv, mp, covered = assemble(0, b)
    dcov = sum(1 for a, n in covered for i in range(a, a + n) if mv[i] != vram[i])
    gmap = vram[0x800:0x1000]
    r_mine = render(gmap, mv, mp)
    r_ref = render(gmap, vram, pal)
    px = sum(1 for x in range(240) for y in range(160)
             if r_mine.getpixel((x, y)) != r_ref.getpixel((x, y)))
    print(f'byte {b}: VRAM covered diff={dcov}, render diff vs capture = {px}/38400 px', flush=True)
