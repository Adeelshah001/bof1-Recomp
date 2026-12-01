#!/usr/bin/env python3
"""Trace #9 rig probe 8: poke tests in a settled (+5,-5,-6) battle.
(a) zero [0x03004E1C] -> does palette bank 3 red drop?
(b) overwrite shadow B bank3 entry4 -> is B maintained per-frame?"""
import sys, struct
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
from tcp_drive import Client
from map_battle import trigger_battle, read_all

ST = '/home/hatch/workspace/bof-drive-assessment/tools/states'
c = Client(8943)
print(c.call(cmd='ping'), flush=True)

def bank3_pal():
    pal = read_all(c, 'read_pal', 0x400)
    return pal[96:128]
def word(addr):
    return struct.unpack('<H', c.iwram(addr - 0x03000000, 2))[0]

c.call(cmd='savestate_load', path=f'{ST}/bof1r_field_spot.state')
c.run(30)
assert trigger_battle(c)
c.run(600)
print('settled: [0x03004E1C] =', word(0x03004E1C), 'bank3:', bank3_pal().hex(), flush=True)

print('--- poke [0x03004E1C] = 0 ---', flush=True)
c.call(cmd='write_mem', addr=0x03004E1C, hex='0000')
c.run(120)
print('after 120f: [0x03004E1C] =', word(0x03004E1C), 'bank3:', bank3_pal().hex(), flush=True)
c.run(600)
print('after +600f: [0x03004E1C] =', word(0x03004E1C), 'bank3:', bank3_pal().hex(), flush=True)

print('--- poke shadow B bank3 entry4 = 0x7FFF ---', flush=True)
c.call(cmd='write_mem', addr=0x02021228, hex='ff7f')
c.run(2)
ew = read_all(c, 'read_ewram', 0x40000)
print('after 2f: B bank3 e4 =', ew[0x21228 - 0x20000:0x21228 - 0x20000 + 2].hex(), flush=True)
c.run(120)
ew = read_all(c, 'read_ewram', 0x40000)
print('after 120f: B bank3 e4 =', ew[0x21228 - 0x20000:0x21228 - 0x20000 + 2].hex(),
      'bank3 pal:', bank3_pal().hex(), flush=True)
