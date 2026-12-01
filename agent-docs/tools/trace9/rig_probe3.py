#!/usr/bin/env python3
"""Trace #9 rig probe 3: one battle from the field spot, settled until
bank 3 is stable across checks; report the exact per-channel offset of
palette banks 3-5 vs the recipe, plus shadow A/B offsets."""
import sys, struct
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace7')
from tcp_drive import Client
import pairing as P
from map_battle import trigger_battle, in_battle

ST = '/home/hatch/workspace/bof-drive-assessment/tools/states'
c = Client(8943)
print(c.call(cmd='ping'), flush=True)

def read_all(cmd, total):
    out = b''
    while len(out) < total:
        r = c.call(cmd=cmd, addr=len(out), len=min(0x2000, total - len(out)))
        out += bytes.fromhex(r['data'])
    return out

def bank(pal, k): return list(struct.unpack('<16H', pal[k * 32:(k + 1) * 32]))
def rgb(v): return (v & 31, (v >> 5) & 31, (v >> 10) & 31)

def offset_report(name, mine, ref):
    for k in (3, 4, 5):
        ds = set()
        for a, b in zip(bank(mine, k), bank(ref, k)):
            ds.add(tuple(x - y for x, y in zip(rgb(a), rgb(b))))
        print(f'  {name} bank {k}: channel deltas vs recipe: {sorted(ds)}', flush=True)

recipe = P.palette_shadow([P.pal_B(0), P.pal_A(4)])

c.call(cmd='savestate_load', path=f'{ST}/bof1r_field_spot.state')
c.run(30)
print('triggering...', flush=True)
ok = trigger_battle(c)
print('in battle:', ok, 'dispcnt:', hex(c.io()['dispcnt']), flush=True)
prev = None
for i in range(14):
    c.run(200)
    pal = read_all('read_pal', 0x400)
    b3 = pal[96:128]
    stable = (b3 == prev)
    print(f'  settle +{(i + 1) * 200}f: bank3 stable={stable}', flush=True)
    prev = b3
    if stable and i >= 2:
        break
pal = read_all('read_pal', 0x400)
ew = read_all('read_ewram', 0x40000)
A, B = ew[0x20FC0:0x20FC0 + 512], ew[0x211C0:0x211C0 + 512]
print('palette RAM vs recipe:', flush=True)
offset_report('palRAM', pal, recipe)
print('shadow A vs recipe:', flush=True)
offset_report('A', A, recipe)
print('shadow B vs recipe:', flush=True)
offset_report('B', B, recipe)
print('shadow B vs shadow A:', flush=True)
offset_report('B-A', B, A)
c.shot('/home/hatch/workspace/bof-drive-assessment/tools/trace9/probe3_shot.png')
print('screenshot saved', flush=True)
