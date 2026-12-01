#!/usr/bin/env python3
"""Trace #10: end-to-end verification of the FIXED enumerate3 stack.
1) Look 23 regression: fixed render of (mid 0, byte 4) must equal the
   delivered look23 PNG exactly (it was the one proven look).
2) All 65 mass captures: render(ground(T), fixed-assembled VRAM,
   recipe palette) vs render(ground(T), capture VRAM, same palette)
   must be 0 pixel diffs (palette cancels; VRAM is what is tested).
3) Report assemble(0,4) vs pristine capture byte diffs 0x4000..0xC000.
"""
import sys, json
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace7')
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace8')
import pairing as P
from decode_map import uniform_zone_ground
from enumerate3 import layers_for, layer_bytes, BV
from render_looks import render
from PIL import Image

BASE = '/home/hatch/workspace/bof-drive-assessment'

def assemble(mid, b, use_B=True):
    vram = bytearray(0x10000)
    for addr, src, size in layers_for(mid, b, use_B):
        vram[addr:addr + size] = layer_bytes(addr, src, size)
    pal = P.palette_shadow([P.pal_B(mid) if use_B else [], P.pal_A(b)])
    return bytes(vram), pal

def pxdiff(a, b):
    return sum(1 for x in range(240) for y in range(160)
               if a.getpixel((x, y)) != b.getpixel((x, y)))

# 1) look 23 regression
vram4, pal4 = assemble(0, 4)
g9 = uniform_zone_ground(6, 9)[0]
img = render(g9, vram4, pal4)
old = Image.open(f'{BASE}/assets/battle-backgrounds/battlelooks/look23_grassland-water-edge_b04.png').convert('RGB')
print(f'look 23 fixed render vs delivered PNG: {pxdiff(img, old)} px differ')
bd = sum(1 for i in range(0x4000, 0xC000) if vram4[i] != BV[i])
print(f'assemble(0,4) vs pristine capture VRAM 0x4000..0xC000: {bd} bytes differ')

# 2) all captures
log = json.load(open(f'{BASE}/tools/trace10/caps/capture_log.json'))
worst = []
for Ts, info in sorted(log.items(), key=lambda kv: int(kv[0])):
    T, b = int(Ts), info['byte']
    if info['status'] != 'ok': continue
    V = open(f'{BASE}/tools/trace10/caps/vram_b{b:03d}.bin', 'rb').read()
    fv, pal = assemble(0, b)
    g = uniform_zone_ground(6, T)[0]
    d = pxdiff(render(g, fv, pal), render(g, V, pal))
    worst.append((d, T, b))
    if d: print(f'T={T} b={b}: {d} px differ  <-- FAIL')
print(f'captures checked: {len(worst)}, all-zero: {all(d == 0 for d, _, _ in worst)}')
