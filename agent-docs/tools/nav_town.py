#!/usr/bin/env python3
"""Walk south out of Drogen (map 1) to the overworld (map 0). Greedy:
prefer DOWN; if blocked, sidestep LEFT/RIGHT (alternating) then retry.
Logs every attempt so the route is replayable. Port 8942."""
import sys, struct
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
from tcp_drive import Client
from map_battle import hold, pos, in_battle, win_battle, CAP

DOWN, UP, LEFT, RIGHT = 0x080, 0x040, 0x020, 0x010
NAMES = {DOWN: 'D', UP: 'U', LEFT: 'L', RIGHT: 'R'}
c = Client(8942)

def map_id():
    return struct.unpack_from('<I', c.iwram(0x2484, 4), 0)[0]

def step(bit, frames=16):
    p0 = pos(c)
    hold(c, bit, frames)
    if in_battle(c):
        print('  battle! winning...', win_battle(c), flush=True)
    return p0, pos(c)

# measure one step
p0, p1 = step(DOWN, 16)
print(f'measure DOWN16: {p0} -> {p1} map {map_id()}', flush=True)

route = []
blocked_streak = 0
side = LEFT
for i in range(300):
    if map_id() == 0:
        break
    p0, p1 = step(DOWN, 16)
    if p1 != p0:
        route.append('D')
        blocked_streak = 0
        print(f'{i}: D {p0} -> {p1} map {map_id()}', flush=True)
    else:
        blocked_streak += 1
        # sidestep: alternate sides, widen the sidestep as streak grows
        n_side = 1 + (blocked_streak // 3)
        print(f'{i}: D blocked at {p0} map {map_id()}; sidestep {NAMES[side]}x{n_side}', flush=True)
        for _ in range(n_side):
            q0, q1 = step(side, 16)
            route.append(NAMES[side])
            print(f'    {NAMES[side]} {q0} -> {q1} map {map_id()}', flush=True)
            if map_id() == 0:
                break
        if blocked_streak % 3 == 0:
            side = RIGHT if side == LEFT else LEFT
print('final: map', map_id(), 'pos', pos(c), flush=True)
print('route:', ''.join(route), flush=True)
c.shot(f'{CAP}/nav_02_after_town.png')
print('DONE')
