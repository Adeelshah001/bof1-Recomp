#!/usr/bin/env python3
"""Trace #8 Q4: render every distinct battle look in true colour.

Assembly per look = the measured stack (see enumerate3.py). Ground =
descriptor-6 uniform-zone ground for the look's zone type T
(decode_map). Render = trace #7's BG2 window renderer (charbase
0x4000, scroll (264,0), backdrop = palette[0]).
Validation: the starting-area look (MAP_ID 0, byte 4, T=9) is checked
against the pristine rig capture (VRAM diff over covered ranges,
palette banks 1-6, and a reference render from the captured VRAM/PAL).
"""
import sys, os, json, struct
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace7')
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace8')
import pairing as P
from decode_map import uniform_zone_ground
from PIL import Image
from enumerate3 import layers_for, layer_bytes, ZONE_OF_BYTE

BASE = '/home/hatch/workspace/bof-drive-assessment'
OUT = f'{BASE}/assets/battle-backgrounds/battlelooks'
os.makedirs(OUT, exist_ok=True)
BV = open(f'{BASE}/tools/trace7/pristine/battle_vram.bin', 'rb').read()
BP = open(f'{BASE}/tools/trace7/pristine/battle_pal.bin', 'rb').read()

def rgb15(v):
    r, g, b = v & 31, (v >> 5) & 31, (v >> 10) & 31
    return ((r << 3) | (r >> 2), (g << 3) | (g >> 2), (b << 3) | (b >> 2))

def render(ground, vram, pal):
    img = Image.new('RGB', (240, 160))
    px = img.load()
    backdrop = rgb15(struct.unpack_from('<H', pal, 0)[0])
    for sy in range(160):
        my = sy % 256
        for sx in range(240):
            mx = (sx + 264) % 256
            cell = struct.unpack_from('<H', ground, (my // 8) * 64 + (mx // 8) * 2)[0]
            tile, tx, ty = cell & 0x3FF, mx % 8, my % 8
            if (cell >> 10) & 1: tx = 7 - tx
            if (cell >> 11) & 1: ty = 7 - ty
            byte = vram[0x4000 + tile * 32 + ty * 4 + tx // 2]
            ci = (byte >> 4) if tx % 2 else (byte & 0xF)
            if ci:
                bank = (cell >> 12) & 0xF
                px[sx, sy] = rgb15(struct.unpack_from('<H', pal, (bank * 16 + ci) * 2)[0])
            else:
                px[sx, sy] = backdrop
    return img

def assemble(mid, b, use_B=True):
    vram = bytearray(0x10000)
    covered = []
    for addr, src, size in layers_for(mid, b, use_B):
        vram[addr:addr + size] = layer_bytes(addr, src, size)
        covered.append((addr, size))
    pal = P.palette_shadow([P.pal_B(mid) if use_B else [], P.pal_A(b)])
    return bytes(vram), pal, covered

_ground_cache = {}
def ground_of(T):
    if T not in _ground_cache:
        _ground_cache[T] = uniform_zone_ground(6, T)[0]
    return _ground_cache[T]

ZONE_NAMES = {9: 'grassland-water-edge', 0: 'grassland-dirt-patches',
              3: 'grassland-rocky', 8: 'grassland-rocky', 14: 'grassland-rocky',
              22: 'grassland-rocky', 5: 'open-water', 15: 'open-water',
              18: 'open-water', 35: 'open-water', 2: 'grassland-sparse-dirt',
              4: 'grassland-sparse-dirt', 26: 'grassland-plain',
              64: 'grassland-plain', 29: 'shore-edge', 30: 'shore-edge',
              45: 'dark-grassland', 54: 'dark-grassland',
              10: 'dirt-boulders', 55: 'grassland-stream',
              47: 'dark-woven', 57: 'patch-fragments', 59: 'patch-fragments'}

def main():
    L = json.load(open(f'{BASE}/tools/trace8/looks.json'))
    looks = sorted(L['looks'], key=lambda l: (l['T'], l['byte'], l['mid']))
    # ---- validation of the proven look first ----
    vram, pal, covered = assemble(0, 4)
    diff_cov = sum(1 for a, n in covered for i in range(a, a + n) if vram[i] != BV[i])
    pal_diff = sum(1 for i in range(0x20, 0xE0) if pal[i] != BP[i])
    g9 = ground_of(9)
    ground_diff = sum(1 for i in range(2048) if g9[i] != BV[0x800 + i])
    mine = render(g9, vram, pal)
    ref = render(g9, BV, BP)
    px_diff = sum(1 for x in range(240) for y in range(160)
                  if mine.getpixel((x, y)) != ref.getpixel((x, y)))
    print(f'VALIDATION (MAP 0, byte 4): VRAM covered-range diff={diff_cov}, '
          f'palette banks1-6 diff={pal_diff}, uniform ground vs capture map diff={ground_diff}/2048, '
          f'render diff={px_diff}/38400 px')
    # ---- render all looks ----
    manifest = []
    for n, l in enumerate(looks, 1):
        mid, b, T = l['mid'], l['byte'], l['T']
        vram, pal, _ = assemble(mid, b)
        img = render(ground_of(T), vram, pal)
        slug = ZONE_NAMES.get(T, f'zone{T}')
        fn = f'look{n:02d}_{slug}_b{b:02d}.png'
        img.save(f'{OUT}/{fn}')
        manifest.append(dict(n=n, file=fn, T=T, mid=mid, byte=b,
                             n_pairs=l['n_pairs'], proof='PROVEN' if (mid == 0 and b == 4) else 'STATIC-DERIVED'))
    # tier-2-only looks (scripted/dynamic bytes, host map unknown)
    keys = {(l['T'], l['tilehash'], l['palhash']) for l in L['looks']}
    n = len(manifest)
    for bs, v in sorted(L['tier2'].items(), key=lambda kv: int(kv[0])):
        if (v['T'], v['tilehash'], v['palhash']) in keys: continue
        b = int(bs); n += 1
        vram, pal, _ = assemble(0, b, use_B=False)
        img = render(ground_of(v['T']), vram, pal)
        slug = ZONE_NAMES.get(v['T'], f'zone{v["T"]}')
        fn = f'look{n:02d}_{slug}_b{b:02d}_scripted.png'
        img.save(f'{OUT}/{fn}')
        manifest.append(dict(n=n, file=fn, T=v['T'], mid=None, byte=b,
                             n_pairs=0, proof='STATIC-DERIVED (scripted byte; host map unknown)',
                             uncovered=v['uncovered'], palB_independent=v['palB_independent']))
    json.dump(manifest, open(f'{OUT}/manifest.json', 'w'), indent=1)
    print(f'rendered {len(manifest)} looks into {OUT}')

if __name__ == '__main__':
    main()
