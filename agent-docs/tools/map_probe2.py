#!/usr/bin/env python3
"""Screenshot at A + long-walk probe per direction."""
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

def hold(bit, n):
    v = 0x3FF & ~bit
    c.call(cmd='set_keyinput', value=v)
    c.call(cmd='run_frames', n=n, value=v)

c.call(cmd='savestate_load', path=f'{STATES}/bof1r_overworld.state')
c.call(cmd='set_keyinput', value=0x3FF)
c.run(20)
print('shot:', c.shot(f'{CAP}/map_start.png'), 'pos', pos(), flush=True)

for d, bit in [('RIGHT', 0x010), ('LEFT', 0x020), ('DOWN', 0x080), ('UP', 0x040)]:
    c.call(cmd='savestate_load', path=f'{STATES}/bof1r_overworld.state')
    c.call(cmd='set_keyinput', value=0x3FF)
    c.run(20)
    p0 = pos()
    for _ in range(75):  # 75*16 = 1200 frames
        if c.io()['dispcnt'] == 0x3F00:
            print(d, 'BATTLE triggered', flush=True)
            break
        hold(bit, 16)
    c.call(cmd='set_keyinput', value=0x3FF)
    p1 = pos()
    print(d, p0, '->', p1, 'delta', (p1[0] - p0[0], p1[1] - p0[1]), flush=True)
print('DONE')
