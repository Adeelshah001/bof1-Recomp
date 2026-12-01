#!/usr/bin/env python3
"""Trace #9 step 8: hunt the (R,G,B) offset state in the IWRAM snapshots."""
import struct
BASE = '/home/hatch/workspace/bof-drive-assessment/assets/battle-backgrounds/captures'
pris = '/home/hatch/workspace/bof-drive-assessment/tools/trace7/pristine'
bi = open(f'{BASE}/brightb_iwram.bin', 'rb').read()
di = open(f'{BASE}/darkb_iwram.bin', 'rb').read()
pi = open(f'{pris}/battle_iwram.bin', 'rb').read()

print('IWRAM 0x03000800-0x03000860 (u32 rows):')
for off in range(0x800, 0x860, 16):
    print(f'  0x{0x03000000+off:08x}: bright={bi[off:off+16].hex()} dark={di[off:off+16].hex()} pris={pi[off:off+16].hex()}')

print()
print('search s8 triples (r, -5, -6): bright expects (2,-5,-6), dark (0,-5,-6), pristine (0,0,0)-ish')
for name, iw, r in (('bright', bi, 2), ('dark', di, 0)):
    pat = bytes([r, 0xFB, 0xFA])
    hits = [i for i in range(len(iw) - 2) if iw[i:i + 3] == pat]
    print(f'  {name}: s8 triple {pat.hex()} at IWRAM offsets {[hex(0x03000000 + h) for h in hits]}')
    pat16 = struct.pack('<hhh', r, -5, -6)
    hits = [i for i in range(len(iw) - 5) if iw[i:i + 6] == pat16]
    print(f'  {name}: s16 triple at {[hex(0x03000000 + h) for h in hits]}')
    # any (x, -5, -6) s8 with x in 0..4
    hits = [(i, iw[i]) for i in range(len(iw) - 2) if iw[i + 1] == 0xFB and iw[i + 2] == 0xFA and iw[i] <= 4]
    print(f'  {name}: any (x,-5,-6) s8: {[(hex(0x03000000 + i), x) for i, x in hits]}')

print()
print('pristine battle IWRAM 0x03000814-0x03000840:', pi[0x814:0x840].hex())
print('dark     battle IWRAM 0x03000814-0x03000840:', di[0x814:0x840].hex())
print('bright   battle IWRAM 0x03000814-0x03000840:', bi[0x814:0x840].hex())
