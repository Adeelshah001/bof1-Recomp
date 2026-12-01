#!/usr/bin/env python3
"""Trace #9 step 7: shadow A vs B offset relationship in EVERY EWRAM capture."""
import struct, glob

def bank(pal, k): return list(struct.unpack('<16H', pal[k * 32:(k + 1) * 32]))
def rgb(v): return (v & 31, (v >> 5) & 31, (v >> 10) & 31)

def offset_of(A, B, k):
    """If B[k] == clamp(A[k] + off) for a single rgb offset, return it."""
    ba, bb = bank(A, k), bank(B, k)
    if ba == bb: return 'equal'
    # candidate offset from the entry with mid-range channels
    for i in range(16):
        ra, ga, bl = rgb(ba[i]); rb, gb, bb2 = rgb(bb[i])
        if 8 <= ra <= 22 and 8 <= ga <= 22 and 8 <= bl <= 22:
            off = (rb - ra, gb - ga, bb2 - bl)
            ok = True
            for j in range(16):
                r2, g2, b2 = rgb(ba[j])
                want = (min(31, max(0, r2 + off[0])), min(31, max(0, g2 + off[1])),
                        min(31, max(0, b2 + off[2])))
                if rgb(bb[j]) != want: ok = False; break
            if ok: return f'offset {off}'
    return 'no single offset'

files = sorted(glob.glob('/home/hatch/workspace/bof-drive-assessment/tools/trace7/pristine/*_ewram.bin')) + \
        sorted(glob.glob('/home/hatch/workspace/bof-drive-assessment/assets/battle-backgrounds/captures/*_ewram.bin'))
for f in files:
    ew = open(f, 'rb').read()
    if len(ew) < 0x211C0 + 512: continue
    A = ew[0x20FC0:0x20FC0 + 512]
    B = ew[0x211C0:0x211C0 + 512]
    name = f.split('/')[-1]
    rels = [offset_of(A, B, k) for k in (3, 4, 5)]
    print(f'{name:28s} banks 3/4/5 B-vs-A: {rels}')
