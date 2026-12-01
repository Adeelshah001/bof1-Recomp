#!/usr/bin/env python3
"""Trace #9 step 6: exactly how shadow B banks 3-5 relate to shadow A,
in the bright and in the dark snapshot."""
import struct
BASE = '/home/hatch/workspace/bof-drive-assessment/assets/battle-backgrounds/captures'
be = open(f'{BASE}/brightb_ewram.bin', 'rb').read()
de = open(f'{BASE}/darkb_ewram.bin', 'rb').read()

def bank(pal, k): return list(struct.unpack('<16H', pal[k * 32:(k + 1) * 32]))
def rgb(v): return (v & 31, (v >> 5) & 31, (v >> 10) & 31)
def tint(v):
    r, g, b = rgb(v)
    return r | (max(0, g - 5) << 5) | (max(0, b - 6) << 10)
def delta(a, b):
    return tuple(x - y for x, y in zip(rgb(a), rgb(b)))

for name, ew in (('BRIGHT', be), ('DARK', de)):
    A = ew[0x20FC0:0x20FC0 + 512]
    B = ew[0x211C0:0x211C0 + 512]
    print(f'--- {name} ---')
    for k in (3, 4, 5):
        ba, bb = bank(A, k), bank(B, k)
        diffs = [(i, delta(bb[i], ba[i])) for i in range(16) if bb[i] != ba[i]]
        tintmatch = all(bb[i] == tint(ba[i]) for i in range(16))
        print(f' bank {k}: B==tint(A) exactly: {tintmatch}; differing entries (idx, B-A rgb delta): {diffs}')
