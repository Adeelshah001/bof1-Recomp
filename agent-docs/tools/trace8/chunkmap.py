#!/usr/bin/env python3
"""Trace #8 Q2: map record-atlas chunks in a battle VRAM dump.
For each record in the table at 0x0819D980, find where its raw data
lands in the VRAM charbase region (0x4000-0x10000). Reports full and
partial (>=256B prefix) matches."""
import sys, struct
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace7')
import pairing as P

def records():
    out = []
    for i in range(300):
        r = 0x0819D980 + i * 6
        src = P.u8(r) | (P.u8(r + 1) << 8) | (P.u8(r + 2) << 16)
        size = P.u16(r + 4)
        if size == 0 or size > 0x8000: continue
        out.append((i, 0x0815327C + src, size))
    return out

def chunkmap(vram):
    hits = []
    region = vram[0x4000:0x10000]
    for i, src, size in records():
        data = P.rom(src, size)
        j = region.find(data)
        if j != -1:
            hits.append((i, 0x4000 + j, size, 'full'))
            continue
        # partial: longest prefix >= 256 present anywhere
        lo, hi = 256, size
        best = 0
        while lo <= hi:
            mid = (lo + hi) // 2
            if region.find(data[:mid]) != -1: best = mid; lo = mid + 1
            else: hi = mid - 1
        if best >= 256:
            j = region.find(data[:best])
            hits.append((i, 0x4000 + j, best, f'prefix/{size}'))
    return hits

if __name__ == '__main__':
    for path in sys.argv[1:]:
        vram = open(path, 'rb').read()
        print(f'== {path}')
        for i, dest, n, kind in chunkmap(vram):
            print(f'   rec {i:3d} -> VRAM 0x{dest:04X}  {n}B {kind}')
