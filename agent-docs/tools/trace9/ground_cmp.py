#!/usr/bin/env python3
"""Trace #9 step 9: compare the dark battle's BG2 ground map with the
bright (pristine) one — same tiles? different palette bits? which zone?"""
import sys, struct
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace7')
from decode_map import uniform_zone_ground

BASE = '/home/hatch/workspace/bof-drive-assessment'
dark_vram = open(f'{BASE}/tools/trace8/dark_vram.bin', 'rb').read()
pris_vram = open(f'{BASE}/tools/trace7/pristine/battle_vram.bin', 'rb').read()
dg, pg = dark_vram[0x800:0x1000], pris_vram[0x800:0x1000]

dc = [struct.unpack_from('<H', dg, i * 2)[0] for i in range(1024)]
pc = [struct.unpack_from('<H', pg, i * 2)[0] for i in range(1024)]
ndiff = sum(1 for a, b in zip(dc, pc) if a != b)
print(f'ground cells differing dark vs pristine: {ndiff}/1024')
tile_only = sum(1 for a, b in zip(dc, pc) if (a & 0x3FF) != (b & 0x3FF))
pal_only = sum(1 for a, b in zip(dc, pc) if (a & 0x3FF) == (b & 0x3FF) and a != b)
print(f'  tile-index differs: {tile_only}; same tile but attr/palette bits differ: {pal_only}')
print(f'  palette banks used dark: {sorted({(c >> 12) & 0xF for c in dc})}, '
      f'pristine: {sorted({(c >> 12) & 0xF for c in pc})}')

print()
print('match each ground against all 66 uniform-zone grounds (descriptor 6):')
for name, g in (('dark', dg), ('pristine', pg)):
    scores = []
    for T in range(66):
        ug, _ = uniform_zone_ground(6, T)
        n = sum(1 for i in range(2048) if ug[i] != g[i])
        scores.append((n, T))
    scores.sort()
    print(f'  {name}: best matches (byte diffs, zone): {scores[:4]}')
