#!/usr/bin/env python3
"""Trace #9 rig probe 9: does the battle palette offset follow the
field palette-animation phase? For several field idle times K: load
the field-spot state, idle K frames, snapshot the field shadow B
bank 3/4, trigger a battle, settle, classify the battle offset."""
import sys, struct
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace7')
from tcp_drive import Client
import pairing as P
from map_battle import trigger_battle, read_all

ST = '/home/hatch/workspace/bof-drive-assessment/tools/states'
c = Client(8943)
print(c.call(cmd='ping'), flush=True)
recipe = P.palette_shadow([P.pal_B(0), P.pal_A(4)])
def bank(pal, k): return pal[k * 32:(k + 1) * 32]
def off_bank(b, off):
    out = []
    for i in range(16):
        v = struct.unpack_from('<H', b, i * 2)[0]
        r, g, bl = v & 31, (v >> 5) & 31, (v >> 10) & 31
        out.append(min(31, max(0, r + off[0])) | (min(31, max(0, g + off[1])) << 5)
                   | (min(31, max(0, bl + off[2])) << 10))
    return struct.pack('<16H', *out)
CANDS = [(0, 0, 0), (0, -5, -6), (2, -5, -6), (5, -5, -6), (-5, -5, -5),
         (5, 0, 0), (0, -5, -5), (-5, -5, -6), (3, -5, -6), (1, -5, -6), (4, -5, -6)]
def classify(pal):
    for off in CANDS:
        if bank(pal, 3) == off_bank(bank(recipe, 3), off):
            return off
    return 'UNKNOWN'

for K in (0, 700, 1400, 2100, 2800, 3500, 4200, 4900):
    c.call(cmd='savestate_load', path=f'{ST}/bof1r_field_spot.state')
    c.run(30)
    c.call(cmd='set_keyinput', value=0x3FF)
    if K: c.run(K)
    ew = read_all(c, 'read_ewram', 0x40000)
    B = ew[0x211C0:0x211C0 + 512]
    fb3 = bank(B, 3)[:8].hex()
    fb4 = bank(B, 4)[24:32].hex()
    ok = trigger_battle(c)
    if not ok:
        print(f'K={K}: no battle', flush=True)
        continue
    c.run(600)
    pal = read_all(c, 'read_pal', 0x400)
    print(f'K={K}: fieldB3={fb3} fieldB4tail={fb4} -> battle offset {classify(pal)}', flush=True)
print('done', flush=True)
