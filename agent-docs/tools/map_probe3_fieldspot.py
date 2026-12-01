#!/usr/bin/env python3
"""Probe the field_spot state: screenshot + walk ranges per direction."""
import sys, struct
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
from tcp_drive import Client

CAP = '/home/hatch/workspace/bof-drive-assessment/assets/battle-backgrounds/captures'
STATES = '/home/hatch/workspace/bof-drive-assessment/tools/states'
c = Client(8941)

def pos():
    b = c.iwram(0x2AB0, 8)
    x, y = struct.unpack_from('<II', b, 0)
    return x >> 16, y >> 16

def map_id():
    return struct.unpack('<H', c.iwram(0x2484, 2))[0]

def hold(bit, n):
    v = 0x3FF & ~bit
    c.call(cmd='set_keyinput', value=v)
    c.call(cmd='run_frames', n=n, value=v)

c.call(cmd='savestate_load', path=f'{STATES}/bof1r_field_spot.state')
c.call(cmd='set_keyinput', value=0x3FF)
c.run(20)
print('shot:', c.shot(f'{CAP}/map_fieldspot.png'), 'pos', pos(), 'map_id', map_id(),
      'dispcnt', hex(c.io()['dispcnt']), flush=True)

for d, bit in [('RIGHT', 0x010), ('LEFT', 0x020), ('DOWN', 0x080), ('UP', 0x040)]:
    c.call(cmd='savestate_load', path=f'{STATES}/bof1r_field_spot.state')
    c.call(cmd='set_keyinput', value=0x3FF)
    c.run(20)
    p0 = pos()
    battle = False
    for _ in range(150):  # up to 2400 frames
        if c.io()['dispcnt'] == 0x3F00:
            battle = True
            break
        hold(bit, 16)
    c.call(cmd='set_keyinput', value=0x3FF)
    p1 = pos()
    print(d, p0, '->', p1, 'delta', (p1[0] - p0[0], p1[1] - p0[1]), 'battle:', battle, flush=True)
print('DONE')
