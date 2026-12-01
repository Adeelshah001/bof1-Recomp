#!/usr/bin/env python3
"""Trace #9 step 2: live-vs-live comparison + bank-4 rotation + bank-7 source."""
import sys, struct, glob
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace7')
import pairing as P

BASE = '/home/hatch/workspace/bof-drive-assessment'
dark = open(f'{BASE}/tools/trace8/dark_pal.bin', 'rb').read()

def bank(pal, k): return pal[k * 32:(k + 1) * 32]
def cols(b): return list(struct.unpack('<16H', b))
def rgb(v): return (v & 31, (v >> 5) & 31, (v >> 10) & 31)
def tint(v):
    r, g, b = rgb(v)
    return r | (max(0, g - 5) << 5) | (max(0, b - 6) << 10)
def tint_bank(b): return struct.pack('<16H', *[tint(v) for v in cols(b)])

print('=== live bright captures available ===')
caps = sorted(glob.glob(f'{BASE}/tools/trace7/pristine/*.bin')) + \
       sorted(glob.glob(f'{BASE}/assets/battle-backgrounds/captures/*.bin'))
for c in caps: print(' ', c)

pris = open(f'{BASE}/tools/trace7/pristine/battle_pal.bin', 'rb').read()
print()
print('=== dark vs PRISTINE bright battle capture (live-vs-live), per bank ===')
for k in range(16):
    db, pb = bank(dark, k), bank(pris, k)
    if db == pb: rel = 'IDENTICAL'
    elif db == tint_bank(pb): rel = 'TINT(pristine) exact'
    else:
        nd = sum(1 for a, b in zip(cols(db), cols(pb)) if a != b)
        nt = sum(1 for a, b in zip(cols(db), cols(tint_bank(pb))) if a != b)
        rel = f'other (diff {nd}/16 vs pristine, {nt}/16 vs tint(pristine))'
    print(f'bank {k:2d}: {rel}')

print()
print('=== bank 4: dark[12:16] vs cyclic rotations of tint(pristine[12:16]) ===')
t = [tint(v) for v in cols(bank(pris, 4))[12:16]]
d = cols(bank(dark, 4))[12:16]
print('tint(pristine) 12-15:', [hex(x) for x in t])
print('dark           12-15:', [hex(x) for x in d])
for r in range(4):
    rot = t[-r:] + t[:-r] if r else t
    print(f'  rotate-right {r}: match={rot == d}')
print('bank 4 entries 0-11 tint-exact vs pristine:',
      all(tint(p) == dd for p, dd in zip(cols(bank(pris, 4))[:12], cols(bank(dark, 4))[:12])))

print()
print('=== bank 7: dark vs pristine; swapper group-3 candidates ===')
print('dark bank7 == pristine bank7:', bank(dark, 7) == bank(pris, 7))
# swapper: bank 7 src byte = rom[0x081A7A7C + 0x100 + (v&3)*64 + 3]; bank = anchor + byte<<5
for vc in range(4):
    sb = P.u8(0x081A7A7C + 0x100 + vc * 64 + 3)
    cand = P.rom(P.ANCHOR + (sb << 5), 32)
    print(f'  v&3={vc}: srcbyte=0x{sb:02x} -> matches dark7: {cand == bank(dark, 7)}, '
          f'matches pristine7: {cand == bank(pris, 7)}')
# also: which anchor offset is dark bank 7 / pristine bank 7?
region = P.rom(P.ANCHOR, 0x10000)
for name, pal in (('dark', dark), ('pristine', pris)):
    i = region.find(bank(pal, 7))
    print(f'  {name} bank7 verbatim at anchor+0x{i:x}' if i >= 0 else f'  {name} bank7 not in anchor region')
    i = region.find(bank(pal, 6))
    print(f'  {name} bank6 verbatim at anchor+0x{i:x}' if i >= 0 else f'  {name} bank6 not in anchor region')
