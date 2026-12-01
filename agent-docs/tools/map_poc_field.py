#!/usr/bin/env python3
"""Causality test: fill the persistent 0-3 field (0x02018C00..0x02019150)
with one value, walk a step (force re-stream), screenshot the field,
then trigger a battle and capture it. Usage: map_poc_field.py <value> <tag>"""
import sys
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
from tcp_drive import Client
from map_battle import trigger_battle, win_battle, capture_battle, in_battle, hold, pos, CAP, STATES

VAL = int(sys.argv[1], 0)
TAG = sys.argv[2]
START, END = 0x02018C00, 0x02019150

c = Client(8941)
c.call(cmd='savestate_load', path=f'{STATES}/bof1r_field_spot.state')
c.call(cmd='set_keyinput', value=0x3FF)
c.run(30)
print('before edit pos', pos(c), flush=True)

chunk = bytes([VAL]) * 0x200
addr = START
while addr < END:
    n = min(0x200, END - addr)
    r = c.call(cmd='write_mem', addr=addr, hex=chunk[:n].hex())
    assert r.get('ok'), r
    addr += n
print(f'filled 0x{START:08X}..0x{END:08X} with 0x{VAL:02X}', flush=True)

hold(c, 0x010, 300)  # RIGHT a step (force tile re-stream)
hold(c, 0x020, 300)  # back LEFT
c.run(30)
print('after edit pos', pos(c), 'shot:', c.shot(f'{CAP}/mapbuf_{TAG}_field.png'), flush=True)

ok = trigger_battle(c)
print('battle triggered:', ok, flush=True)
if ok:
    capture_battle(c, TAG)
    print('win:', win_battle(c), flush=True)
print('DONE')
