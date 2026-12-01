#!/usr/bin/env python3
"""Trace #9 Q4: render the dark twins of the 85 random-encounter looks.

Dark recipe (proven byte-exact on 5 live battles, trace #9 steps 7-8):
palette = pal_B(mid) + pal_A(byte) recipe with banks 3-5 blended by
W = 0x18A0 (per channel: out = min(31, max(0, ch - W_ch) + add_ch),
W as BGR555 = subtract (R0, G5, B6), adds = (0,0,0) -- the dark state,
ambient cycle index 4/5 with red add 0). Ground/VRAM unchanged.

Validation: look 23 (MAP 0, byte 4, zone 9) is rendered against the
trace-#8 dark capture (dark_vram.bin + dark_pal.bin); the capture's
bank-4 water entries sit at cycle rotation right-by-1, so the
validation render applies that rotation to bank 4 entries 12-15.
Delivered twins keep the same bank-4 phase as their bright siblings.
"""
import sys, os, json, struct
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace7')
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace8')
import pairing as P
from decode_map import uniform_zone_ground
from PIL import Image
from enumerate3 import layers_for, layer_bytes

BASE = '/home/hatch/workspace/bof-drive-assessment'
OUT = f'{BASE}/assets/battle-backgrounds/battlelooks'
W_WORD = 0x18A0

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

def blend_bank(pal, k, W=0x18A0, add=(0, 0, 0)):
    wr, wg, wb = W & 31, (W >> 5) & 31, (W >> 10) & 31
    out = bytearray(pal)
    for i in range(16):
        v = struct.unpack_from('<H', pal, (k * 16 + i) * 2)[0]
        r, g, b = v & 31, (v >> 5) & 31, (v >> 10) & 31
        r = min(31, max(0, r - wr) + add[0])
        g = min(31, max(0, g - wg) + add[1])
        b = min(31, max(0, b - wb) + add[2])
        struct.pack_into('<H', out, (k * 16 + i) * 2, r | (g << 5) | (b << 10))
    return bytes(out)

def dark_pal(pal, bank4_rot=0):
    for k in (3, 4, 5):
        pal = blend_bank(pal, k)
    if bank4_rot:
        ent = [struct.unpack_from('<H', pal, (4 * 16 + 12 + i) * 2)[0] for i in range(4)]
        ent = ent[-bank4_rot:] + ent[:-bank4_rot]
        pal = bytearray(pal)
        for i, v in enumerate(ent):
            struct.pack_into('<H', pal, (4 * 16 + 12 + i) * 2, v)
        pal = bytes(pal)
    return pal

def assemble(mid, b):
    vram = bytearray(0x10000)
    for addr, src, size in layers_for(mid, b, True):
        vram[addr:addr + size] = layer_bytes(addr, src, size)
    pal = P.palette_shadow([P.pal_B(mid), P.pal_A(b)])
    return bytes(vram), pal

_ground_cache = {}
def ground_of(T):
    if T not in _ground_cache:
        _ground_cache[T] = uniform_zone_ground(6, T)[0]
    return _ground_cache[T]

def main():
    manifest = json.load(open(f'{OUT}/manifest.json'))
    random_looks = [e for e in manifest if e['n_pairs'] > 0]
    assert len(random_looks) == 85, len(random_looks)
    # ---- validation: look 23 vs the dark capture ----
    DV = open(f'{BASE}/tools/trace8/dark_vram.bin', 'rb').read()
    DP = open(f'{BASE}/tools/trace8/dark_pal.bin', 'rb').read()
    e23 = next(e for e in random_looks if e['n'] == 23)
    vram, pal = assemble(e23['mid'], e23['byte'])
    g = ground_of(e23['T'])
    cap_ground = DV[0x800:0x800 + 2048]
    ref = render(cap_ground, DV, DP)
    for rot in (0, 1, 2, 3):
        mine = render(g, vram, dark_pal(pal, bank4_rot=rot))
        d = sum(1 for x in range(240) for y in range(160)
                if mine.getpixel((x, y)) != ref.getpixel((x, y)))
        print(f'VALIDATION look23 dark vs capture (bank4 rot={rot}): {d}/38400 px differ')
    # ---- render all 85 dark twins (bright-sibling bank-4 phase) ----
    twins = []
    for e in random_looks:
        vram, pal = assemble(e['mid'], e['byte'])
        img = render(ground_of(e['T']), vram, dark_pal(pal))
        fn = f"look{e['n']:02d}_dark.png"
        img.save(f'{OUT}/{fn}')
        twins.append(dict(n=e['n'], file=fn, bright=e['file'], T=e['T'],
                          mid=e['mid'], byte=e['byte']))
    json.dump(twins, open(f'{BASE}/tools/trace9/dark_twins.json', 'w'), indent=1)
    print(f'rendered {len(twins)} dark twins into {OUT}')

if __name__ == '__main__':
    main()
