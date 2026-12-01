#!/usr/bin/env python3
"""Scoring search: semantic-class pattern of the visible landmass vs EWRAM/IWRAM.

Constraints: different class => different value (safe); adjacent same-class
=> equal value (likely). Score every offset; report the best."""
import numpy as np

CAP = '/home/hatch/workspace/bof-drive-assessment/assets/battle-backgrounds/captures'
sem = np.load('/tmp/semgrid.npy')  # 16 rows x 32 cols of class chars

# pattern window: metatile cols 0..10, rows 0..15
WIN = sem[:, 0:11]
H, W = WIN.shape
print('window classes:\n', '\n'.join(''.join(r) for r in WIN))

cells = [(x, y) for y in range(H) for x in range(W)]
cls = {c: WIN[c[1], c[0]] for c in cells}
eq_pairs, ne_pairs = [], []
for i, a in enumerate(cells):
    for j, b in enumerate(cells):
        if j <= i:
            continue
        if cls[a] == cls[b]:
            # only adjacent pairs (likely same authored metatile)
            if abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1:
                eq_pairs.append((i, j))
        else:
            ne_pairs.append((i, j))
rng = np.random.default_rng(3)
ne_pairs = [ne_pairs[k] for k in rng.choice(len(ne_pairs), size=140, replace=False)]
print(f'constraints: {len(eq_pairs)} EQ, {len(ne_pairs)} NE, total {len(eq_pairs) + len(ne_pairs)}')

def run(arr, label, strides, rotations):
    best = []
    n = len(arr)
    for rot in rotations:
        W2 = np.roll(WIN, rot, axis=0)
        cls2 = {c: W2[c[1], c[0]] for c in cells}
        eq2 = [(i, j) for (i, j) in eq_pairs if cls2[cells[i]] == cls2[cells[j]]]
        ne2 = [(i, j) for (i, j) in ne_pairs if cls2[cells[i]] != cls2[cells[j]]]
        tot = len(eq2) + len(ne2)
        for stride in strides:
            for transpose in (False, True):
                deltas = []
                for (x, y) in cells:
                    dx, dy = (y, x) if transpose else (x, y)
                    deltas.append(dy * stride + dx)
                maxd = max(deltas)
                if maxd >= n:
                    continue
                base = np.arange(n - maxd)
                score = np.zeros(len(base), dtype=np.int32)
                for (i, j) in eq2:
                    score += (arr[base + deltas[i]] == arr[base + deltas[j]])
                for (i, j) in ne2:
                    score += (arr[base + deltas[i]] != arr[base + deltas[j]])
                k = int(np.argmax(score))
                best.append((int(score[k]), tot, label, stride, transpose, rot, k))
    return best

EW = open(f'{CAP}/mapf_ewram_a.bin', 'rb').read()
IW = open(f'{CAP}/mapf_iwram_a.bin', 'rb').read()
strides = [16, 24, 32, 40, 48, 64, 80, 96, 128, 160, 192, 256, 320, 384, 512]
results = []
for label, raw in [('EWRAM', EW), ('IWRAM', IW)]:
    for cs, arr in [('u8', np.frombuffer(raw, dtype=np.uint8).astype(np.int64)),
                    ('u16', np.frombuffer(raw, dtype='<u2').astype(np.int64))]:
        results += run(arr, f'{label}-{cs}', strides, rotations=[0])
results.sort(reverse=True)
for s, tot, label, stride, tr, rot, off in results[:10]:
    cs = 1 if label.endswith('u8') else 2
    base_addr = 0x02000000 if label.startswith('EWRAM') else 0x03000000
    print(f'score {s}/{tot}  {label} stride={stride} transpose={tr} rot={rot} '
          f'origin_cell={off} addr=0x{base_addr + off * cs:08X}')
