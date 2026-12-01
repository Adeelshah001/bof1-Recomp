#!/usr/bin/env python3
"""Grab palette + fresh VRAM at field-spot A for layer rendering."""
import sys
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
from tcp_drive import Client

CAP = '/home/hatch/workspace/bof-drive-assessment/assets/battle-backgrounds/captures'
STATES = '/home/hatch/workspace/bof-drive-assessment/tools/states'
c = Client(8941)

def read_all(cmd, total):
    out = b''
    while len(out) < total:
        r = c.call(cmd=cmd, addr=len(out), len=min(0x2000, total - len(out)))
        assert r.get('ok'), r
        out += bytes.fromhex(r['data'])
    return out

c.call(cmd='savestate_load', path=f'{STATES}/bof1r_field_spot.state')
c.call(cmd='set_keyinput', value=0x3FF)
c.run(20)
open(f'{CAP}/mapf_pal_a.bin', 'wb').write(read_all('read_pal', 0x400))
open(f'{CAP}/mapf_vram_a.bin', 'wb').write(read_all('read_vram', 0x18000))
print('pal + vram re-dumped at A; io:', c.io())
print('DONE')
