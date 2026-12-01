#!/usr/bin/env python3
"""Trace #9 rig probe 11: map the offset cycle. For each K: load the
field-spot state, idle K, read the frame counter [0x03004840] just
before triggering, trigger, settle, save the palette and print the
per-bank delta sets vs the recipe."""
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
def bank(pal, k): return list(struct.unpack('<16H', pal[k * 32:(k + 1) * 32]))
def rgb(v): return (v & 31, (v >> 5) & 31, (v >> 10) & 31)
def deltas(pal, k):
    ds = set()
    for a, b in zip(bank(pal, k), bank(recipe, k)):
        ds.add(tuple(x - y for x, y in zip(rgb(a), rgb(b))))
    return sorted(ds)

for K in (700, 1400, 2100, 4200, 5600, 7000):
    c.call(cmd='savestate_load', path=f'{ST}/bof1r_field_spot.state')
    c.run(30)
    c.call(cmd='set_keyinput', value=0x3FF)
    if K: c.run(K)
    fc = struct.unpack('<I', c.iwram(0x4840, 4))[0]
    ok = trigger_battle(c)
    if not ok:
        print(f'K={K}: no battle', flush=True)
        continue
    fc2 = struct.unpack('<I', c.iwram(0x4840, 4))[0]
    c.run(600)
    pal = read_all(c, 'read_pal', 0x400)
    open(f'{OUT}/cycle_k{K}_pal.bin', 'wb').write(pal)
    print(f'K={K}: framecounter pre={fc} post={fc2} bank3 deltas={deltas(pal, 3)}', flush=True)
print('done', flush=True)
