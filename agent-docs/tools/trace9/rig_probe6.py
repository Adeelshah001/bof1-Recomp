#!/usr/bin/env python3
"""Trace #9 rig probe 6: timeline of palette bank 3 after battle entry."""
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
def tint_bank(b):
    out = []
    for i in range(16):
        v = struct.unpack_from('<H', b, i * 2)[0]
        r, g, bl = v & 31, (v >> 5) & 31, (v >> 10) & 31
        out.append(r | (max(0, g - 5) << 5) | (max(0, bl - 6) << 10))
    return struct.pack('<16H', *out)
def off_bank(b, off):
    out = []
    for i in range(16):
        v = struct.unpack_from('<H', b, i * 2)[0]
        r, g, bl = v & 31, (v >> 5) & 31, (v >> 10) & 31
        out.append(min(31, max(0, r + off[0])) | (min(31, max(0, g + off[1])) << 5)
                   | (min(31, max(0, bl + off[2])) << 10))
    return struct.pack('<16H', *out)

FIELD3 = bytes.fromhex('0300d401300187014c21c81023002f19cc10a90c870827010601e400c300a300')
NAMES = [
    ('FIELD', FIELD3),
    ('RECIPE', bank(recipe, 3)),
    ('TINT(0,-5,-6)', tint_bank(bank(recipe, 3))),
    ('OFF(+5,-5,-6)', off_bank(bank(recipe, 3), (5, -5, -6))),
    ('OFF(+2,-5,-6)', off_bank(bank(recipe, 3), (2, -5, -6))),
]
def classify(b3):
    for name, ref in NAMES:
        if b3 == ref: return name
    return 'OTHER ' + b3.hex()[:24]

c.call(cmd='savestate_load', path=f'{ST}/bof1r_field_spot.state')
c.run(30)
print('field bank3 (pal):', classify(bank(read_all(c, 'read_pal', 0x400), 3)), flush=True)
ok = trigger_battle(c)
print('in battle:', ok, flush=True)
total = 0
for i in range(16):
    c.run(200)
    total += 200
    pal = read_all(c, 'read_pal', 0x400)
    ew = read_all(c, 'read_ewram', 0x40000)
    A = ew[0x20FC0:0x20FC0 + 512]
    B = ew[0x211C0:0x211C0 + 512]
    print(f'+{total}f: pal={classify(bank(pal, 3))} A={classify(bank(A, 3))} B={classify(bank(B, 3))}',
          flush=True)
