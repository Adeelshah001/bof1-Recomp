#!/usr/bin/env python3
"""Chunk-style search: small windows (fit inside one map chunk), small strides.
Window 1: bridge area, tilemap metatiles cols 1..6, rows 4..7.
Window 2: tilemap metatiles cols 0..7, rows 8..15."""
import numpy as np

CAP = '/home/hatch/workspace/bof-drive-assessment/assets/battle-backgrounds/captures'
sem = np.load('/tmp/semgrid.npy')
EW = open(f'{CAP}/mapf_ewram_a.bin', 'rb').read()
IW = open(f'{CAP}/mapf_iwram_a.bin', 'rb').read()

def score_window(win, arr, strides):
    H, W = win.shape
    cells = [(x, y) for y in range(H) for x in range(W)]
    cls = {c: win[c[1], c[0]] for c in cells}
    pairs = []
    for i, a in enumerate(cells):
        for j, b in enumerate(cells):
            if j > i:
                pairs.append((i, j, cls[a] == cls[b]))
    best = []
    n = len(arr)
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
            for (i, j, eq) in pairs:
                if eq:
                    score += (arr[base + deltas[i]] == arr[base + deltas[j]])
                else:
                    score += (arr[base + deltas[i]] != arr[base + deltas[j]])
            k = int(np.argmax(score))
            best.append((int(score[k]), len(pairs), stride, transpose, k))
    return best

windows = {'bridge6x4': sem[4:8, 1:7], 'land8x8': sem[8:16, 0:8]}
for wname, win in windows.items():
    print(f'--- window {wname} ---\n' + '\n'.join(''.join(r) for r in win))
    for label, raw in [('EWRAM', EW), ('IWRAM', IW)]:
        for cs, arr in [('u8', np.frombuffer(raw, dtype=np.uint8).astype(np.int64)),
                        ('u16', np.frombuffer(raw, dtype='<u2').astype(np.int64))]:
            for s, tot, stride, tr, off in score_window(win, arr, [4, 8, 16, 32, 64]):
                if s >= 0.92 * tot:
                    addr = (0x02000000 if label == 'EWRAM' else 0x03000000) + off * (1 if cs == 'u8' else 2)
                    print(f'  {label}-{cs} stride={stride} tr={tr} score {s}/{tot} origin=0x{addr:08X}')
    print('  (only >=92% shown)')
print('done')
