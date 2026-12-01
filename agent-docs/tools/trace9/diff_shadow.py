#!/usr/bin/env python3
"""Trace #9 step 4: are the palette SHADOWS in the dark snapshot tinted,
or only palette RAM? Extract shadows + zone grid from brightb/darkb EWRAM."""
import struct

BASE = '/home/hatch/workspace/bof-drive-assessment/assets/battle-backgrounds/captures'
be = open(f'{BASE}/brightb_ewram.bin', 'rb').read()
de = open(f'{BASE}/darkb_ewram.bin', 'rb').read()
dark_palram = open('/home/hatch/workspace/bof-drive-assessment/tools/trace8/dark_pal.bin', 'rb').read()

def bank(pal, k): return pal[k * 32:(k + 1) * 32]
def cols(b): return list(struct.unpack('<16H', b))
def tint(v):
    r, g, b = v & 31, (v >> 5) & 31, (v >> 10) & 31
    return r | (max(0, g - 5) << 5) | (max(0, b - 6) << 10)
def tint_bank(b): return struct.pack('<16H', *[tint(v) for v in cols(b)])

for name, off in (('shadow A 0x02020FC0', 0x20FC0), ('shadow B 0x020211C0', 0x211C0)):
    bs, ds = be[off:off + 512], de[off:off + 512]
    print(f'--- {name} ---')
    for k in range(16):
        bb, db = bank(bs, k), bank(ds, k)
        if bb == db: rel = 'IDENTICAL'
        elif db == tint_bank(bb): rel = 'dark = TINT(bright shadow) exact'
        elif db == bank(dark_palram, k): rel = 'dark shadow == dark palette RAM'
        else:
            n = sum(1 for a, b in zip(cols(db), cols(bb)) if a != b)
            rel = f'other (diff {n}/16 vs bright shadow)'
        print(f'  bank {k:2d}: {rel}')
    print(f'  dark shadow == dark_pal.bin (whole 512B): {ds == dark_palram}')
    print(f'  bright shadow banks3-5 == dark palram banks3-5 tinted back? '
          f'b3 tint match: {tint_bank(bank(bs,3)) == bank(dark_palram,3)}')

# zone grid 0x0202B1C0: how far do bright/dark agree?
zg_b, zg_d = be[0x2B1C0:0x2B1C0 + 0x2000], de[0x2B1C0:0x2B1C0 + 0x2000]
nd = sum(1 for a, b in zip(zg_b, zg_d) if a != b)
print(f'zone grid 0x0202B1C0..+0x2000: {nd} bytes differ')
# zone-type byte planted at 0x0202B7AF
print(f'0x0202B7AF: bright=0x{be[0x2B7AF]:02x} dark=0x{de[0x2B7AF]:02x}')
# shadow-adjacent globals: byte at 0x030043DC is IWRAM; check EWRAM around shadows
for off in (0x20FC0 - 16, 0x211C0 - 16):
    print(f'EWRAM 0x{0x02000000+off:08x}..: bright={be[off:off+16].hex()} dark={de[off:off+16].hex()}')
