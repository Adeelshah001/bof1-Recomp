#!/usr/bin/env python3
"""Diff the field-spot EWRAM/IWRAM dumps: which regions changed per move?"""
CAP = '/home/hatch/workspace/bof-drive-assessment/assets/battle-backgrounds/captures'

def load(region, tag):
    return open(f'{CAP}/mapf_{region}_{tag}.bin', 'rb').read()

def regions(a, b, gap=16):
    diffs = [i for i in range(len(a)) if a[i] != b[i]]
    if not diffs:
        return [], 0
    regs = []
    start = prev = diffs[0]
    for i in diffs[1:]:
        if i - prev > gap:
            regs.append((start, prev + 1))
            start = i
        prev = i
    regs.append((start, prev + 1))
    return regs, len(diffs)

for region in ['ewram', 'iwram']:
    A = load(region, 'a'); B = load(region, 'b'); C = load(region, 'c'); D = load(region, 'd')
    base = 0x02000000 if region == 'ewram' else 0x03000000
    for name, X, Y, mv in [('A->B', A, B, 'dx+48'), ('A->C', A, C, 'dx-16'), ('C->D', C, D, 'dy+16')]:
        regs, n = regions(X, Y)
        big = [(s, e) for s, e in regs if e - s >= 8]
        print(f'{region} {name} ({mv}): {n} bytes changed, {len(regs)} regions, {len(big)} regions >=8B')
        for s, e in big[:25]:
            print(f'   {hex(base + s)}..{hex(base + e)}  ({e - s} B)')
    print()
