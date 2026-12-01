#!/usr/bin/env python3
"""Equality-pattern search: find the VRAM ground pattern inside EWRAM A.

Pattern = metatile signatures (sorted tile-number multisets of 2x2 blocks)
from VRAM BG2 (base 0). Search EWRAM as u8 and u16 cells, many strides,
normal and transposed orientation, using pairwise equality constraints.
"""
import struct
import numpy as np

CAP = '/home/hatch/workspace/bof-drive-assessment/assets/battle-backgrounds/captures'
V = open(f'{CAP}/mapf_vram_a.bin', 'rb').read()
EW = open(f'{CAP}/mapf_ewram_a.bin', 'rb').read()

# --- BG2 tilemap: 64x32 entries, size-1 layout (two 32x32 screens side by side)
def entry(x, y):
    idx = (1024 if x >= 32 else 0) + y * 32 + (x % 32)
    return struct.unpack_from('<H', V, idx * 2)[0]

# --- metatile signature grid (32x16 metatiles over the 64x32 tile grid)
sig = {}
for my in range(16):
    for mx in range(32):
        tiles = tuple(sorted(entry(mx * 2 + dx, my * 2 + dy) & 0x3FF
                             for dy in range(2) for dx in range(2)))
        sig[(mx, my)] = tiles

# --- pattern window: metatiles cols 0..9, rows 0..9
W, H = 10, 10
win = [[sig[(x, y)] for x in range(W)] for y in range(H)]
# equality constraints: pairs of flat indices
eq_pairs, ne_pairs = [], []
cells = [(x, y) for y in range(H) for x in range(W)]
for i, (x1, y1) in enumerate(cells):
    for j, (x2, y2) in enumerate(cells):
        if j <= i:
            continue
        if win[y1][x1] == win[y2][x2]:
            eq_pairs.append((i, j))
        else:
            ne_pairs.append((i, j))
print(f'pattern: {len(eq_pairs)} equal pairs, {len(ne_pairs)} unequal pairs')
# keep a strong subset: all equal pairs (they are the restrictive ones), sample unequal
rng = np.random.default_rng(7)
ne_pairs = [ne_pairs[k] for k in rng.choice(len(ne_pairs), size=min(60, len(ne_pairs)), replace=False)]

def flat(x, y, transpose):
    return (x * H + y) if transpose else (y * W + x)

def search(cells_arr, cellsize, transpose):
    n = len(cells_arr)
    hits = []
    for stride in [16, 20, 24, 32, 40, 48, 56, 64, 80, 96, 128, 160, 192, 256, 320, 512]:
        # offset deltas for each window cell, in cells
        deltas = []
        for (x, y) in cells:
            dx, dy = (y, x) if transpose else (x, y)
            deltas.append(dy * stride + dx)
        maxd = max(deltas)
        if maxd >= n:
            continue
        base = np.arange(n - maxd)
        ok = np.ones(len(base), dtype=bool)
        for (i, j) in eq_pairs:
            ok &= cells_arr[base + deltas[i]] == cells_arr[base + deltas[j]]
            if not ok.any():
                break
        if not ok.any():
            continue
        for (i, j) in ne_pairs:
            ok &= cells_arr[base + deltas[i]] != cells_arr[base + deltas[j]]
            if not ok.any():
                break
        for off in np.nonzero(ok)[0]:
            hits.append((stride, int(off)))
    return hits

for cellsize, arr in [('u8', np.frombuffer(EW, dtype=np.uint8).astype(np.int64)),
                      ('u16', np.frombuffer(EW, dtype='<u2').astype(np.int64))]:
    for transpose in [False, True]:
        hits = search(arr, cellsize, transpose)
        for stride, off in hits:
            addr = 0x02000000 + off * (1 if cellsize == 'u8' else 2)
            print(f'HIT cellsize={cellsize} transpose={transpose} stride={stride} '
                  f'window_origin_cell={off} addr=0x{addr:08X}')
print('search done')
