#!/usr/bin/env python3
"""NE-focused scoring search: different semantic class MUST mean different value.

Window = landmass cols 0..10, rows 0..15 of the semantic grid.
NE pairs: all cross-class pairs (sampled). EQ pairs: only within W/S/D classes.
Also tries all 16 row rotations (circular window buffers)."""
import numpy as np

CAP = '/home/hatch/workspace/bof-drive-assessment/assets/battle-backgrounds/captures'
sem = np.load('/tmp/semgrid.npy')
WIN = sem[:, 0:11]
H, W = WIN.shape
cells = [(x, y) for y in range(H) for x in range(W)]

def build_pairs(win):
    cls = {c: win[c[1], c[0]] for c in cells}
    ne, eq = [], []
    for i, a in enumerate(cells):
        for j, b in enumerate(cells):
            if j <= i:
                continue
            if cls[a] != cls[b]:
                ne.append((i, j))
            elif cls[a] in 'WSD':
                eq.append((i, j))
    return ne, eq

rng = np.random.default_rng(11)
EW = open(f'{CAP}/mapf_ewram_a.bin', 'rb').read()
IW = open(f'{CAP}/mapf_iwram_a.bin', 'rb').read()
strides = [32, 48, 64, 96, 128, 160, 192, 256, 512]
results = []
for rot in range(16):
    win = np.roll(WIN, rot, axis=0)
    ne, eq = build_pairs(win)
    ne_s = [ne[k] for k in rng.choice(len(ne), size=min(300, len(ne)), replace=False)]
    eq_s = [eq[k] for k in rng.choice(len(eq), size=min(120, len(eq)), replace=False)] if eq else []
    for label, raw in [('EWRAM', EW), ('IWRAM', IW)]:
        for cs, arr in [('u8', np.frombuffer(raw, dtype=np.uint8).astype(np.int64)),
                        ('u16', np.frombuffer(raw, dtype='<u2').astype(np.int64))]:
            n = len(arr)
            for stride in strides:
                deltas = [y * stride + x for (x, y) in cells]
                maxd = max(deltas)
                if maxd >= n:
                    continue
                base = np.arange(n - maxd)
                nes = np.zeros(len(base), dtype=np.int32)
                for (i, j) in ne_s:
                    nes += (arr[base + deltas[i]] != arr[base + deltas[j]])
                k = int(np.argmax(nes))
                if nes[k] < 0.97 * len(ne_s):
                    continue
                eqs = sum(int(arr[k + deltas[i]] == arr[k + deltas[j]]) for (i, j) in eq_s)
                results.append((int(nes[k]), len(ne_s), eqs, len(eq_s), label, cs, stride, rot, k))
    print(f'rot {rot} done, candidates so far: {len(results)}', flush=True)

results.sort(reverse=True)
for nes, net, eqs, eqt, label, cs, stride, rot, off in results[:12]:
    base_addr = 0x02000000 if label == 'EWRAM' else 0x03000000
    addr = base_addr + off * (1 if cs == 'u8' else 2)
    print(f'NE {nes}/{net} EQ {eqs}/{eqt}  {label}-{cs} stride={stride} rot={rot} origin=0x{addr:08X}')
print('done')
