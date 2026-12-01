#!/usr/bin/env python3
"""Analyze EWRAM 0x0203EE90..0x0203FAF0 across dumps A-D: shifted-copy? structure?"""
import numpy as np
CAP = '/home/hatch/workspace/bof-drive-assessment/assets/battle-backgrounds/captures'
D = {t: open(f'{CAP}/mapf_ewram_{t}.bin', 'rb').read() for t in 'abcd'}
BASE, LEN = 0x3EE90, 0xC60

for t in 'abcd':
    r = D[t][BASE:BASE + LEN]
    u, counts = np.unique(np.frombuffer(r, dtype=np.uint8), return_counts=True)
    print(f'{t}: {len(u)} distinct byte values; top: ' +
          ', '.join(f'{v:02x}x{c}' for v, c in sorted(zip(u, counts), key=lambda z: -z[1])[:6]))

A = np.frombuffer(D['a'][BASE:BASE + LEN], dtype=np.uint8).astype(int)
B = np.frombuffer(D['b'][BASE:BASE + LEN], dtype=np.uint8).astype(int)
C = np.frombuffer(D['c'][BASE:BASE + LEN], dtype=np.uint8).astype(int)
# shift test: does B equal A shifted by s bytes (content moved within the region)?
for name, X in [('B', B), ('C', C)]:
    best = []
    for s in range(-1024, 1025):
        if s >= 0:
            a, b = A[:LEN - s], X[s:]
        else:
            a, b = A[-s:], X[:LEN + s]
        if len(a) < 500:
            continue
        m = (a == b).mean()
        best.append((m, s))
    best.sort(reverse=True)
    print(name, 'best shifts (match%, bytes):', [(f'{m:.2f}', s) for m, s in best[:5]])
# u16 view shift test too (in u16 units)
A16 = np.frombuffer(D['a'][BASE:BASE + LEN], dtype='<u2').astype(int)
B16 = np.frombuffer(D['b'][BASE:BASE + LEN], dtype='<u2').astype(int)
best = []
for s in range(-256, 257):
    if s >= 0:
        a, b = A16[:len(A16) - s], B16[s:]
    else:
        a, b = A16[-s:], B16[:len(B16) + s]
    if len(a) < 200:
        continue
    best.append(((a == b).mean(), s))
best.sort(reverse=True)
print('u16 best shifts:', [(f'{m:.2f}', s) for m, s in best[:5]])
