#!/usr/bin/env python3
"""Trace #9 rig probe 5: roll many battles from the field-spot state;
for each, record idle frames, field position + zone byte + RNG state
before the trigger, position at trigger, and the settled uniform
offset of palette banks 3-5 vs the recipe. Correlate the selector."""
import sys, struct
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace7')
from tcp_drive import Client
import pairing as P
from map_battle import trigger_battle, in_battle, pos, read_all

ST = '/home/hatch/workspace/bof-drive-assessment/tools/states'
OUT = '/home/hatch/workspace/bof-drive-assessment/tools/trace9/rolls'
import os
os.makedirs(OUT, exist_ok=True)
c = Client(8943)
print(c.call(cmd='ping'), flush=True)

recipe = P.palette_shadow([P.pal_B(0), P.pal_A(4)])

def bank(pal, k): return list(struct.unpack('<16H', pal[k * 32:(k + 1) * 32]))
def rgb(v): return (v & 31, (v >> 5) & 31, (v >> 10) & 31)

def fit_offset(mine, ref, k):
    """Find uniform clamped offset (dr,dg,db) with mine[k]==clamp(ref[k]+off), or None."""
    for dr in range(-8, 9):
        for dg in range(-8, 9):
            for db in range(-8, 9):
                ok = True
                for a, b in zip(bank(mine, k), bank(ref, k)):
                    r, g, bl = rgb(b)
                    want = (min(31, max(0, r + dr)), min(31, max(0, g + dg)),
                            min(31, max(0, bl + db)))
                    if rgb(a) != want: ok = False; break
                if ok: return (dr, dg, db)
    return None

for attempt in range(1, 13):
    c.call(cmd='savestate_load', path=f'{ST}/bof1r_field_spot.state')
    c.run(30)
    idle = attempt * 211
    c.call(cmd='set_keyinput', value=0x3FF)
    c.run(idle)
    iw = read_all(c, 'read_iwram', 0x8000)
    fpos = pos(c)
    zone = iw[0x45B1]
    rng = iw[0x800:0x808].hex()
    ok = trigger_battle(c)
    if not ok:
        print(f'#{attempt}: no battle', flush=True)
        continue
    tpos = pos(c)
    c.run(600)
    pal = read_all(c, 'read_pal', 0x400)
    offs = [fit_offset(pal, recipe, k) for k in (3, 4, 5)]
    print(f'#{attempt}: idle={idle} fieldpos={fpos} zone=0x{zone:02x} rng={rng} '
          f'triggerpos={tpos} offsets(3,4,5)={offs}', flush=True)
    open(f'{OUT}/roll{attempt}_battle_iwram.bin', 'wb').write(read_all(c, 'read_iwram', 0x8000))
    open(f'{OUT}/roll{attempt}_battle_pal.bin', 'wb').write(pal)
print('done', flush=True)
