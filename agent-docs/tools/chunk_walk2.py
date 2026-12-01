#!/usr/bin/env python3
"""JOB 1b: longer wander from nav_north.state with (a) a stationary
control pair (time/audio churn baseline) and (b) EWRAM dumps every
>=128px of displacement, tracking battles between dumps so clean
(no-battle) pairs can be isolated. North/west-biased visited-memory
walker (no state reloads). Port 8942."""
import sys, struct, json
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
from tcp_drive import Client
from map_battle import hold, pos, in_battle, win_battle, read_all, CAP, STATES

DOWN, UP, LEFT, RIGHT = 0x080, 0x040, 0x020, 0x010
DELTA = {UP: (0, -1), LEFT: (-1, 0), RIGHT: (1, 0), DOWN: (0, 1)}
PREF = [UP, LEFT, RIGHT, DOWN]
c = Client(8942)

def map_id():
    return struct.unpack_from('<I', c.iwram(0x2484, 4), 0)[0]

def dump(tag):
    open(f'{CAP}/chunk2_{tag}.bin', 'wb').write(read_all(c, 'read_ewram', 0x40000))
    print(f'dump {tag} at {pos(c)} map {map_id()}', flush=True)

c.call(cmd='savestate_load', path=f'{STATES}/nav_north.state')
c.call(cmd='set_keyinput', value=0x3FF)
c.run(90)
print('start', pos(c), 'map', map_id(), flush=True)

# stationary control pair: idle 600 frames between dumps, no movement
dump('s00')
c.run(600)
dump('s01')

visited = {}
battles_since_dump = 0
total_battles = 0
log = [{'tag': 'w00', 'pos': pos(c), 'battles_since_prev': 0}]
dump('w00')
last_dump_pos = pos(c)
di = 1
steps = 0
while di <= 10 and steps < 4000:
    steps += 1
    cur = pos(c)
    tile = (cur[0] // 16, cur[1] // 16)
    visited[tile] = visited.get(tile, 0) + 1
    # order directions by (visited count of target tile, preference)
    cand = sorted(PREF, key=lambda b: (visited.get((tile[0] + DELTA[b][0], tile[1] + DELTA[b][1]), 0), PREF.index(b)))
    moved = False
    for bit in cand:
        for _try in range(2):
            p0 = pos(c)
            hold(c, bit, 16)
            if in_battle(c):
                ok = win_battle(c)
                battles_since_dump += 1; total_battles += 1
                print(f'  battle #{total_battles} win={ok} at {pos(c)}', flush=True)
            p1 = pos(c)
            if p1 != p0:
                moved = True
                break
        if moved:
            break
    if not moved:
        print('boxed in at', pos(c), flush=True)
        break
    if map_id() != 0:
        print('left overworld, map', map_id(), 'at', pos(c), flush=True)
        break
    dx = pos(c)[0] - last_dump_pos[0]; dy = pos(c)[1] - last_dump_pos[1]
    if dx * dx + dy * dy >= 128 * 128:
        tag = f'w{di:02d}'
        dump(tag)
        log.append({'tag': tag, 'pos': pos(c), 'battles_since_prev': battles_since_dump})
        battles_since_dump = 0
        last_dump_pos = pos(c)
        di += 1

json.dump(log, open(f'{CAP}/chunk2_walk_log.json', 'w'), indent=1)
c.call(cmd='savestate_save', path=f'{STATES}/chunk_walk2_end.state')
c.shot(f'{CAP}/chunk2_end.png')
print('log:', log)
print('DONE')
