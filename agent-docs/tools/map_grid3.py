#!/usr/bin/env python3
"""Raw-byte look at 0x02018C00..0x02019600: where does the 0-3 structure live?"""
import numpy as np
CAP = '/home/hatch/workspace/bof-drive-assessment/assets/battle-backgrounds/captures'
EW = open(f'{CAP}/mapf_ewram_a.bin', 'rb').read()

seg = EW[0x18C00:0x19600]
u, cnt = np.unique(np.frombuffer(seg, dtype=np.uint8), return_counts=True)
print('distinct bytes in 0x02018C00..0x02019600:', len(u))
print('values:', ', '.join(f'{v:02x}x{c}' for v, c in zip(u, cnt) if c >= 3))

for start in range(0x18C00, 0x19600, 0x100):
    print(f'--- 0x{0x02000000 + start:08X} (stride 32) ---')
    for r in range(8):
        row = EW[start + r * 32: start + r * 32 + 32]
        print(' '.join(f'{b:x}' for b in row))
