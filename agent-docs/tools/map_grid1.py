#!/usr/bin/env python3
"""Visualize candidate EWRAM region + VRAM tilemap layers as grids."""
import struct
CAP = '/home/hatch/workspace/bof-drive-assessment/assets/battle-backgrounds/captures'
A = open(f'{CAP}/mapf_ewram_a.bin', 'rb').read()
V = open(f'{CAP}/mapf_vram_a.bin', 'rb').read()

def grid_bytes(buf, start, rows, stride):
    for r in range(rows):
        row = buf[start + r * stride: start + (r + 1) * stride]
        print(' '.join(f'{b:02x}' for b in row))

print('=== EWRAM 0x02019FC0, stride 64, bytes ===')
grid_bytes(A, 0x19FC0, 32, 64)
print()
print('=== EWRAM 0x0201AFC0, stride 64, bytes ===')
grid_bytes(A, 0x1AFC0, 32, 64)
print()
# VRAM tilemaps: 4 layers, bases from BGCNT decode, 64x32 u16 entries (two 32x32 screens)
for name, base in [('BG2 base0x0000', 0x0000), ('BG3 base0x1000', 0x1000),
                   ('BG0 base0x2000', 0x2000), ('BG1 base0x3000', 0x3000)]:
    print(f'=== VRAM {name}: tile numbers, rows 0..31, cols 0..63 (L screen | R screen) ===')
    for r in range(32):
        vals = []
        for half in range(2):
            for cc in range(32):
                e = struct.unpack_from('<H', V, base + (half * 1024 + r * 32 + cc) * 2)[0]
                vals.append(e & 0x3FF)
        print(' '.join(f'{v:3x}' for v in vals))
    print()
