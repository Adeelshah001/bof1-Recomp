#!/usr/bin/env python3
"""Classify each 16x16 metatile of the BG2 render into a semantic class grid."""
import numpy as np
from PIL import Image

CAP = '/home/hatch/workspace/bof-drive-assessment/assets/battle-backgrounds/captures'
img = np.asarray(Image.open(f'{CAP}/layer_BG2.png').convert('RGB')).astype(int)

def classify(block):
    flat = block.reshape(-1, 3)
    dark = (flat.sum(axis=1) < 110).mean()
    if dark > 0.55:
        return ' '  # empty / unloaded
    r, g, b = flat.mean(axis=0)
    if b > r + 25 and b >= g:
        return 'W'  # water
    if abs(r - g) < 18 and abs(g - b) < 18:
        return 'S'  # stone / bridge
    if g >= r and g >= b:
        return 'G' if g > 90 else 'T'  # grass / tree-dark green
    if r > g > b:
        return 'D'  # dirt / cliff brown
    return '?'

print('    ' + ''.join(f'{x % 10}' for x in range(32)))
grid = []
for my in range(16):
    row = ''
    for mx in range(32):
        row += classify(img[my * 16:(my + 1) * 16, mx * 16:(mx + 1) * 16])
    grid.append(row)
    print(f'{my:3d} {row}')
np.save('/tmp/semgrid.npy', np.array([list(r) for r in grid]))
