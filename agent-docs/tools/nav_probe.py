#!/usr/bin/env python3
"""Navigation probe: world state (inn 446) -> Drogen (1) -> overworld (0).
Logs pos/map_id per step; screenshots at each stage. Port 8942."""
import sys, struct
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
from tcp_drive import Client
from map_battle import hold, pos, in_battle, win_battle, CAP, STATES

DOWN, UP, LEFT, RIGHT = 0x080, 0x040, 0x020, 0x010
c = Client(8942)

def map_id():
    return struct.unpack_from('<I', c.iwram(0x2484, 4), 0)[0]

def step(bit, frames=16):
    hold(c, bit, frames)
    if in_battle(c):
        print('  battle! winning...', win_battle(c), flush=True)

c.call(cmd='savestate_load', path=f'{STATES}/bof1r_world.state')
c.call(cmd='set_keyinput', value=0x3FF)
c.run(60)
print('loaded: map', map_id(), 'pos', pos(c), flush=True)
c.shot(f'{CAP}/nav_00_inn.png')

# --- exit the inn: walk DOWN until the map changes ---
for i in range(80):
    if map_id() != 446:
        break
    p0 = pos(c)
    step(DOWN, 16)
    print(f'inn down {i}: {p0} -> {pos(c)} map {map_id()}', flush=True)
print('after inn exit: map', map_id(), 'pos', pos(c), flush=True)
c.shot(f'{CAP}/nav_01_town.png')
print('DONE')
