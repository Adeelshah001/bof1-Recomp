#!/usr/bin/env python3
"""Trace #9 rig probe 10: snapshot field IWRAM at K=0 and K=3000 after
loading the field-spot state (deterministic) to find advancing counters."""
import sys
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
from tcp_drive import Client
from map_battle import read_all

ST = '/home/hatch/workspace/bof-drive-assessment/tools/states'
OUT = '/home/hatch/workspace/bof-drive-assessment/tools/trace9/rolls'
c = Client(8943)
print(c.call(cmd='ping'), flush=True)
for K in (0, 3000):
    c.call(cmd='savestate_load', path=f'{ST}/bof1r_field_spot.state')
    c.run(30)
    c.call(cmd='set_keyinput', value=0x3FF)
    if K: c.run(K)
    open(f'{OUT}/field_k{K}_iwram.bin', 'wb').write(read_all(c, 'read_iwram', 0x8000))
    open(f'{OUT}/field_k{K}_ewram.bin', 'wb').write(read_all(c, 'read_ewram', 0x40000))
    print(f'saved K={K}', flush=True)
print('done', flush=True)
