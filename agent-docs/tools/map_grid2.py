#!/usr/bin/env python3
"""Print u16 grids of the candidate region at several strides."""
import numpy as np
CAP = '/home/hatch/workspace/bof-drive-assessment/assets/battle-backgrounds/captures'
EW = np.frombuffer(open(f'{CAP}/mapf_ewram_a.bin', 'rb').read(), dtype='<u2')

for start_addr, stride, rows in [(0x02019000, 256, 20), (0x02019000, 128, 20)]:
    print(f'=== u16 grid from 0x{start_addr:08X}, stride {stride} ===')
    off = (start_addr - 0x02000000) // 2
    for r in range(rows):
        row = EW[off + r * stride: off + r * stride + 40]
        print(' '.join(f'{v:4x}' for v in row))
    print()

# value stats in the wider area
seg = EW[(0x19000 // 2):(0x1C000 // 2)]
u, cnt = np.unique(seg, return_counts=True)
print('distinct u16 in 0x02019000..0x0201C000:', len(u), 'min', u.min(), 'max', u.max())
print('most common:', ', '.join(f'{v:x}x{c}' for v, c in sorted(zip(u, cnt), key=lambda z: -z[1])[:12]))
