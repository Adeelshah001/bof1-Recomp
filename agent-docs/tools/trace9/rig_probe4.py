#!/usr/bin/env python3
"""Trace #9 rig probe 4: (a) in a dark battle, watch the palette offset
for 8000 frames — does the +5 red decay while G/B stay at -5/-6?
(b) back in the field, watch shadow A/B bank 3 for 12000 frames."""
import sys, struct
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace7')
from tcp_drive import Client
import pairing as P
from map_battle import trigger_battle, in_battle, win_battle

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

recipe = P.palette_shadow([P.pal_B(0), P.pal_A(4)])
def off_str(mine, ref, k=3):
    ds = set()
    for a, b in zip(bank(mine, k), bank(ref, k)):
        ds.add(tuple(x - y for x, y in zip(rgb(a), rgb(b))))
    return sorted(ds)

c.call(cmd='savestate_load', path=f'{ST}/bof1r_field_spot.state')
c.run(30)
print('triggering battle...', flush=True)
assert trigger_battle(c)
c.run(400)
print('--- in battle, offset of palRAM bank3 vs recipe over time ---', flush=True)
for i in range(8):
    pal = read_all('read_pal', 0x400)
    print(f'  +{400 + i * 1000}f: {off_str(pal, recipe)}', flush=True)
    c.run(1000)
print('winning battle...', flush=True)
print('won:', win_battle(c), 'dispcnt:', hex(c.io()['dispcnt']), flush=True)
c.run(400)
print('--- in field, shadow A/B bank 3 over time ---', flush=True)
for i in range(12):
    ew = read_all('read_ewram', 0x40000)
    A, B = ew[0x20FC0:0x20FC0 + 512], ew[0x211C0:0x211C0 + 512]
    pal = read_all('read_pal', 0x400)
    print(f'  field +{i * 1000}f: A3={A[96:128].hex()[:24]}.. B3={B[96:128].hex()[:24]}.. '
          f'pal3==A3:{pal[96:128] == A[96:128]} pal3==B3:{pal[96:128] == B[96:128]}', flush=True)
    c.run(1000)
