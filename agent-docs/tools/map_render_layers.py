#!/usr/bin/env python3
"""Render each field BG layer (512x256) from VRAM+palette dumps at A."""
import struct
from PIL import Image

CAP = '/home/hatch/workspace/bof-drive-assessment/assets/battle-backgrounds/captures'
V = open(f'{CAP}/mapf_vram_a.bin', 'rb').read()
P = open(f'{CAP}/mapf_pal_a.bin', 'rb').read()

def col(i):
    v = struct.unpack_from('<H', P, i * 2)[0]
    return ((v & 31) << 3, ((v >> 5) & 31) << 3, ((v >> 10) & 31) << 3)

LAYERS = [('BG0', 0x2000, 0x4000), ('BG1', 0x3000, 0x4000),
          ('BG2', 0x0000, 0x4000), ('BG3', 0x1000, 0x4000)]
for name, sbase, cbase in LAYERS:
    img = Image.new('RGB', (512, 256))
    px = img.load()
    for ty in range(32):
        for tx in range(64):
            idx = (1024 if tx >= 32 else 0) + ty * 32 + (tx % 32)
            e = struct.unpack_from('<H', V, sbase + idx * 2)[0]
            tile, hf, vf, bank = e & 0x3FF, (e >> 10) & 1, (e >> 11) & 1, (e >> 12) & 0xF
            tbase = cbase + tile * 32
            for y in range(8):
                for x in range(8):
                    sx = 7 - x if hf else x
                    sy = 7 - y if vf else y
                    byte = V[tbase + sy * 4 + sx // 2]
                    nib = (byte >> 4) & 0xF if sx & 1 else byte & 0xF
                    px[tx * 8 + x, ty * 8 + y] = col(bank * 16 + nib) if nib else (24, 24, 24)
    img.save(f'{CAP}/layer_{name}.png')
    print('saved', name)
print('DONE')
