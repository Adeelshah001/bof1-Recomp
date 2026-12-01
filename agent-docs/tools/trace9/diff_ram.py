#!/usr/bin/env python3
"""Trace #9 step 3: diff the saved bright vs dark battle RAM snapshots
(captures/brightb_* vs captures/darkb_*) to find candidate selector bytes."""
import struct

BASE = '/home/hatch/workspace/bof-drive-assessment/assets/battle-backgrounds/captures'

def load(name):
    return open(f'{BASE}/{name}', 'rb').read()

def diff_ranges(a, b, base_addr, name):
    assert len(a) == len(b), (name, len(a), len(b))
    ranges = []
    i = 0
    while i < len(a):
        if a[i] != b[i]:
            j = i
            while j < len(a) and a[j] != b[j]:
                j += 1
            ranges.append((base_addr + i, j - i))
            i = j
        else:
            i += 1
    total = sum(n for _, n in ranges)
    print(f'{name}: {len(a)} bytes, {total} differ in {len(ranges)} ranges')
    return ranges

bi, di = load('brightb_iwram.bin'), load('darkb_iwram.bin')
be, de = load('brightb_ewram.bin'), load('darkb_ewram.bin')
print(f'IWRAM sizes: bright={len(bi)} dark={len(di)}; EWRAM: bright={len(be)} dark={len(de)}')

ri = diff_ranges(bi, di, 0x03000000, 'IWRAM')
print('--- IWRAM differing ranges (addr, len, bright -> dark) ---')
for addr, n in ri:
    off = addr - 0x03000000
    print(f'  0x{addr:08x} len {n:4d}: {bi[off:off+n].hex()} -> {di[off:off+n].hex()}')

re_ = diff_ranges(be, de, 0x02000000, 'EWRAM')
print('--- EWRAM differing ranges >8 bytes, or in areas of interest ---')
for addr, n in re_:
    if n > 8:
        print(f'  0x{addr:08x} len {n}')
print('--- candidate single bytes ---')
cands = {
    'zone byte 0x030045B1': (bi, di, 0x45B1),
    'variant   0x030045B2': (bi, di, 0x45B2),
}
for label, (a, b, off) in cands.items():
    print(f'  {label}: bright=0x{a[off]:02x} dark=0x{b[off]:02x}')
# scene record bytes of interest (IWRAM offsets)
for off, label in [(0x2480, 'scene+0xA0'), (0x248B, 'scene+0xAB/script?'),
                   (0x485E, '0x0300485E'), (0x4F50, 'battle arg 0x03004F50 (u16)'),
                   (0x4EE8, 'override 0x03004EE8 (u32)'), (0x169C, 'pair byte 0x0300169C'),
                   (0x40EC, 'flag 0x030040EC')]:
    n = 4 if 'u32' in label or 'override' in label else (2 if 'u16' in label else 1)
    print(f'  {label}: bright={bi[off:off+n].hex()} dark={di[off:off+n].hex()}')
