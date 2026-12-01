#!/usr/bin/env python3
"""Trace #9 step 1: offline numeric analysis of the dark palette dump.

Compares tools/trace8/dark_pal.bin against the proven bright recipe
pal_B(0) + pal_A(4), per bank and per entry, and tests the zone-swap
hypothesis (0x08028F48) in several application orders.
"""
import sys, struct
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace7')
import pairing as P

BASE = '/home/hatch/workspace/bof-drive-assessment'
dark = open(f'{BASE}/tools/trace8/dark_pal.bin', 'rb').read()
assert len(dark) == 512

def bank(pal, k): return pal[k * 32:(k + 1) * 32]
def cols(b): return list(struct.unpack('<16H', b))
def rgb(v): return (v & 31, (v >> 5) & 31, (v >> 10) & 31)
def tint(v):
    r, g, b = rgb(v)
    return r | (max(0, g - 5) << 5) | (max(0, b - 6) << 10)
def tint_bank(b): return struct.pack('<16H', *[tint(v) for v in cols(b)])

bright = P.palette_shadow([P.pal_B(0), P.pal_A(4)])

print('=== per-bank: dark vs bright(pal_B(0)+pal_A(4)) ===')
for k in range(16):
    db, bb = bank(dark, k), bank(bright, k)
    if db == bb: rel = 'IDENTICAL'
    elif db == tint_bank(bb): rel = 'TINT(bright) exact'
    else:
        nd = sum(1 for a, b_ in zip(cols(db), cols(bb)) if a != b_)
        nt = sum(1 for a, b_ in zip(cols(db), cols(tint_bank(bb))) if a != b_)
        rel = f'other (diff {nd}/16 vs bright, {nt}/16 vs tint(bright))'
    print(f'bank {k:2d}: {rel}')

print()
print('=== zone-swap tests (banks 4-7) ===')
def apply_chunks(sh, chunks):
    sh = bytearray(sh)
    for dest, src, size in chunks:
        sh[dest:dest + size] = P.rom(P.ANCHOR + src, size)
    return bytes(sh)

orders = {
    'B+A+swap': lambda z: apply_chunks(bright, P.zone_swap(z)[1]),
    'B+swap+A': lambda z: apply_chunks(
        apply_chunks(P.palette_shadow([P.pal_B(0)]), P.zone_swap(z)[1]),
        P.pal_A(4)),
    'B+swap (no A)': lambda z: apply_chunks(
        P.palette_shadow([P.pal_B(0)]), P.zone_swap(z)[1]),
}
for name, fn in orders.items():
    hits = []
    for z in range(256):
        out = fn(z)
        if all(bank(out, k) == bank(dark, k) for k in (4, 5, 6, 7)):
            hits.append(z)
    print(f'{name}: zones matching dark banks 4-7 exactly: {hits}')

# per-bank zone-swap match (any zone, B+A+swap order)
print()
print('=== per-bank: does any zone swap reproduce dark bank k from bright? ===')
for k in (4, 5, 6, 7):
    hits = [z for z in range(256)
            if bank(apply_chunks(bright, P.zone_swap(z)[1]), k) == bank(dark, k)]
    print(f'bank {k}: zones {hits[:16]}{"..." if len(hits) > 16 else ""} (n={len(hits)})')

print()
print('=== dark banks 3-7: verbatim / tint source search in anchor region ===')
anchor_region = P.rom(P.ANCHOR, 0x10000)
for k in (3, 4, 5, 6, 7):
    db = bank(dark, k)
    i = anchor_region.find(db)
    verb = f'anchor+0x{i:x}' if i >= 0 else 'no'
    # tint of any anchor window?
    tint_hit = 'no'
    for off in range(0, len(anchor_region) - 32, 2):
        if tint_bank(anchor_region[off:off + 32]) == db:
            tint_hit = f'anchor+0x{off:x}'
            break
    print(f'bank {k}: verbatim in anchor region: {verb}; tint-of-anchor-window: {tint_hit}')

print()
print('=== bank 4 entry-by-entry (dark vs bright vs tint) ===')
db, bb = cols(bank(dark, 4)), cols(bank(bright, 4))
for i, (d, b) in enumerate(zip(db, bb)):
    tag = 'same' if d == b else ('tint' if d == tint(b) else 'FOREIGN')
    extra = ''
    if tag == 'FOREIGN':
        # where does this colour occur? search whole bright shadow + anchor banks
        extra = f' rgb={rgb(d)}'
    print(f'  entry {i:2d}: dark={d:04x} bright={b:04x} tint={tint(b):04x} -> {tag}{extra}')
