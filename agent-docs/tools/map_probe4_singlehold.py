#!/usr/bin/env python3
"""Single continuous hold test: does one long run_frames move Ryu farther?"""
import sys, struct
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
from tcp_drive import Client

STATES = '/home/hatch/workspace/bof-drive-assessment/tools/states'
c = Client(8941)

def pos():
    b = c.iwram(0x2AB0, 8)
    x, y = struct.unpack_from('<II', b, 0)
    return x >> 16, y >> 16

for state in ['bof1r_field_spot.state', 'bof1r_overworld.state']:
    for d, bit in [('RIGHT', 0x010), ('LEFT', 0x020)]:
        c.call(cmd='savestate_load', path=f'{STATES}/{state}')
        c.call(cmd='set_keyinput', value=0x3FF)
        c.run(20)
        p0 = pos()
        v = 0x3FF & ~bit
        c.call(cmd='set_keyinput', value=v)
        c.call(cmd='run_frames', n=1200, value=v)
        c.call(cmd='set_keyinput', value=0x3FF)
        p1 = pos()
        print(state, d, p0, '->', p1, 'delta', (p1[0] - p0[0], p1[1] - p0[1]),
              'dispcnt', hex(c.io()['dispcnt']), flush=True)
print('DONE')
