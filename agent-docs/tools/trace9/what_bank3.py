#!/usr/bin/env python3
"""Trace #9: identify the mystery bank 3 from rig probe 2."""
import sys, struct
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace7')
import pairing as P

mystery = bytes.fromhex('0300d401300187014c21c81023002f19cc10a90c870827010601e400c300a300')
def bank(pal, k): return pal[k * 32:(k + 1) * 32]
def tint_bank(b):
    out = []
    for i in range(16):
        v = struct.unpack_from('<H', b, i * 2)[0]
        r, g, bl = v & 31, (v >> 5) & 31, (v >> 10) & 31
        out.append(r | (max(0, g - 5) << 5) | (max(0, bl - 6) << 10))
    return struct.pack('<16H', *out)

recipe = P.palette_shadow([P.pal_B(0), P.pal_A(4)])
dark = open('/home/hatch/workspace/bof-drive-assessment/tools/trace8/dark_pal.bin', 'rb').read()
pris = open('/home/hatch/workspace/bof-drive-assessment/tools/trace7/pristine/battle_pal.bin', 'rb').read()
b_only = P.palette_shadow([P.pal_B(0)])

cands = {
    'recipe pal_B(0)+pal_A(4) bank3': bank(recipe, 3),
    'tint(recipe) bank3': tint_bank(bank(recipe, 3)),
    'dark_pal.bin bank3': bank(dark, 3),
    'pristine battle bank3': bank(pris, 3),
    'pal_B(0) only bank3': bank(b_only, 3),
}
for name, b in cands.items():
    print(f'{name}: match={b == mystery}')
    if b != mystery:
        n = sum(1 for i in range(16) if b[i * 2:(i + 1) * 2] != mystery[i * 2:(i + 1) * 2])
        print(f'   ({n}/16 entries differ) {b.hex()}')
print('mystery:                ', mystery.hex())
# maybe it is a mid-fade blend between recipe and tint? or recipe bank from another byte?
for b in range(256):
    sh = P.palette_shadow([P.pal_B(0), P.pal_A(b)])
    if bank(sh, 3) == mystery:
        print('matches pal_A byte', b)
    if tint_bank(bank(sh, 3)) == mystery:
        print('matches tint of pal_A byte', b)
# search the mystery bank verbatim in the anchor region
region = P.rom(P.ANCHOR, 0x10000)
i = region.find(mystery)
print('verbatim in anchor region:', f'anchor+0x{i:x}' if i >= 0 else 'no')
