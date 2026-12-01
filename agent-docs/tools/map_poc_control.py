#!/usr/bin/env python3
"""Control for map_poc_field.py: identical inputs/timing, but the 'fill'
writes back the field's ORIGINAL bytes (read from the freshly loaded state).
If the battle matches the baseline (dark dirt), the 0x02 fill was causal.
Usage: map_poc_control.py <tag>"""
import sys
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
from tcp_drive import Client
from map_battle import trigger_battle, win_battle, capture_battle, hold, pos, read_all, CAP, STATES

TAG = sys.argv[1]
START, END = 0x02018C00, 0x02019150

c = Client(8941)
c.call(cmd='savestate_load', path=f'{STATES}/bof1r_field_spot.state')
c.call(cmd='set_keyinput', value=0x3FF)
c.run(30)
print('before edit pos', pos(c), flush=True)

orig = read_all(c, 'read_ewram', 0x40000)[START - 0x02000000:END - 0x02000000]
addr = START
i = 0
while addr < END:
    n = min(0x200, END - addr)
    r = c.call(cmd='write_mem', addr=addr, hex=orig[i:i + n].hex())
    assert r.get('ok'), r
    addr += n
    i += n
print('wrote back original bytes (no-op edit)', flush=True)

hold(c, 0x010, 300)
hold(c, 0x020, 300)
c.run(30)
print('after edit pos', pos(c), 'shot:', c.shot(f'{CAP}/mapbuf_{TAG}_field.png'), flush=True)

ok = trigger_battle(c)
print('battle triggered:', ok, flush=True)
if ok:
    capture_battle(c, TAG)
    print('win:', win_battle(c), flush=True)
print('DONE')
