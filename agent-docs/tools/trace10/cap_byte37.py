#!/usr/bin/env python3
"""Trace #10: capture a REAL byte-0 battle (look 1's config, MAP_ID 0)
by poking the battle-start argument override [0x03004EE8] = 1
(arg u16 = 0x0001 -> script byte 0, low byte 1), then dump
VRAM/palette and the identification state."""
import sys, struct
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
from tcp_drive import Client
from map_battle import trigger_battle, in_battle, read_all, pos

ST = '/home/hatch/workspace/bof-drive-assessment/tools/states'
OUT = '/home/hatch/workspace/bof-drive-assessment/tools/trace10'
c = Client(8943)
print(c.call(cmd='ping'), flush=True)

c.call(cmd='savestate_load', path=f'{ST}/bof1r_field_spot.state')
c.run(30)
mid = struct.unpack('<H', c.iwram(0x2484, 2))[0]
print('MAP_ID:', mid, 'pos:', pos(c), 'dispcnt:', hex(c.io()['dispcnt']), flush=True)
assert mid == 0, 'not on overworld'

r = c.call(cmd='write_mem', addr=0x03004EE8, hex="01250000")
print('poke override:', r, flush=True)
print('readback [0x03004EE8]:', c.iwram(0x4EE8, 4).hex(), flush=True)

ok = trigger_battle(c)
print('in battle:', ok, 'dispcnt:', hex(c.io()['dispcnt']), flush=True)
assert ok
# settle until bank 3 stable
prev = None
for i in range(14):
    c.run(200)
    pal = read_all(c, 'read_pal', 0x400)
    b3 = pal[96:128]
    stable = (b3 == prev)
    print(f'  settle +{(i + 1) * 200}f: bank3 stable={stable}', flush=True)
    prev = b3
    if stable and i >= 2:
        break

iw = c.iwram(0x23E0, 0x100)
print('scene record +0xB (caller-A index):', iw[0xB], flush=True)
print('battle global [0x03004F50]:', c.iwram(0x4F50, 2).hex(), flush=True)
print('blend word [0x03004E0C]:', hex(struct.unpack('<H', c.iwram(0x4E0C, 2))[0]), flush=True)
print('red add [0x03004E1C]:', struct.unpack('<H', c.iwram(0x4E1C, 2))[0], flush=True)
ew = c.call(cmd='read_ewram', addr=0x2DE82, len=1)
print('cycle idx [0x0202DE82]:', bytes.fromhex(ew['data'])[0], flush=True)
print('override after battle:', c.iwram(0x4EE8, 4).hex(), flush=True)
io = c.io()
print('io:', io, flush=True)

vram = read_all(c, 'read_vram', 0x10000)
pal = read_all(c, 'read_pal', 0x400)
open(f'{OUT}/byte37_vram.bin', 'wb').write(vram)
open(f'{OUT}/byte37_pal.bin', 'wb').write(pal)
c.shot(f'{OUT}/byte37_shot.png')
print('dumps saved', flush=True)
