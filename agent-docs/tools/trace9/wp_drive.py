#!/usr/bin/env python3
"""Trace #9 watchpoint driver: load the field-spot state, trigger a
battle, run frames until the rig aborts (watchpoint) or times out."""
import sys
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
from tcp_drive import Client
from map_battle import trigger_battle

ST = '/home/hatch/workspace/bof-drive-assessment/tools/states'
c = Client(8943)
print(c.call(cmd='ping'), flush=True)
c.call(cmd='savestate_load', path=f'{ST}/bof1r_field_spot.state')
c.run(30)
import struct
print('MAP_ID after load:', struct.unpack('<H', c.iwram(0x2484, 2))[0], flush=True)
try:
    ok = trigger_battle(c)
    print('in battle:', ok, flush=True)
    for i in range(30):
        c.run(200)
        print(f'  +{(i + 1) * 200}f still alive', flush=True)
    print('no abort in 6000 frames', flush=True)
except Exception as e:
    print('connection died (watchpoint abort?):', type(e).__name__, e, flush=True)
