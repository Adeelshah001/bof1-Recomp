#!/usr/bin/env python3
"""Trace #9 rig probe 7: roll one no-idle battle (expect the +5 state),
save full IWRAM/EWRAM/palette for the multi-state selector diff."""
import sys, struct
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace7')
from tcp_drive import Client
import pairing as P
from map_battle import trigger_battle, read_all

ST = '/home/hatch/workspace/bof-drive-assessment/tools/states'
OUT = '/home/hatch/workspace/bof-drive-assessment/tools/trace9/rolls'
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

c.call(cmd='savestate_load', path=f'{ST}/bof1r_field_spot.state')
c.run(30)
assert trigger_battle(c)
c.run(600)
pal = read_all(c, 'read_pal', 0x400)
for off in ((5, -5, -6), (0, -5, -6), (2, -5, -6), (-5, -5, -5), (0, 0, 0)):
    if bank(pal, 3) == off_bank(bank(recipe, 3), off):
        print('state offset:', off, flush=True)
        break
else:
    print('state offset: UNKNOWN', bank(pal, 3).hex(), flush=True)
open(f'{OUT}/s4_battle_iwram.bin', 'wb').write(read_all(c, 'read_iwram', 0x8000))
open(f'{OUT}/s4_battle_ewram.bin', 'wb').write(read_all(c, 'read_ewram', 0x40000))
open(f'{OUT}/s4_battle_pal.bin', 'wb').write(pal)
print('saved', flush=True)
