#!/usr/bin/env python3
"""JOB 1c: from nav_north.state walk north to the tree band, then EAST
along it (checking for a north gap each step), dumping full EWRAM every
>=128px displacement. Dumps only taken in a sane field state (never
mid-battle). Tags chunkE_NN. Port 8942."""
import sys, struct, json
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
from tcp_drive import Client
from map_battle import hold, pos, in_battle, win_battle, read_all, CAP, STATES

DOWN, UP, LEFT, RIGHT = 0x080, 0x040, 0x020, 0x010
c = Client(8942)
battles = 0
log = []

def map_id():
    return struct.unpack_from('<I', c.iwram(0x2484, 4), 0)[0]

def field_ok():
    return map_id() == 0 and not in_battle(c) and pos(c)[1] < 10000

def step(bit, frames=16):
    """One hold + settle (encounters manifest a few frames after the
    step); wins any battle it triggers. Returns (moved, battled)."""
    global battles
    p0 = pos(c)
    hold(c, bit, frames)
    c.run(12)
    battled = False
    if in_battle(c):
        win_battle(c)
        battles += 1
        battled = True
    return pos(c) != p0, battled

def dump(tag, note):
    global battles
    if in_battle(c):
        win_battle(c)
        battles += 1
    assert field_ok(), ('dump in bad state', pos(c), map_id())
    open(f'{CAP}/chunkE_{tag}.bin', 'wb').write(read_all(c, 'read_ewram', 0x40000))
    log.append({'tag': tag, 'pos': pos(c), 'battles_total': battles, 'note': note})
    print(f'dump {tag} at {pos(c)} battles_total={battles} ({note})', flush=True)
    json.dump(log, open(f'{CAP}/chunkE_log.json', 'w'), indent=1)

c.call(cmd='savestate_load', path=f'{STATES}/nav_north.state')
c.call(cmd='set_keyinput', value=0x3FF)
c.run(90)
print('start', pos(c), 'map', map_id(), flush=True)
dump('00', 'nav_north start')

# phase 1: north to the band
stall = 0
for i in range(30):
    moved, _ = step(UP)
    if not moved:
        stall += 1
        if stall >= 3:
            break
    else:
        stall = 0
print('band reached at', pos(c), flush=True)
dump('01', 'at tree band, heading east')

# phase 2: east along the band, probing north each iteration
last = pos(c)
di = 2
for i in range(500):
    step(RIGHT)
    step(UP)  # gap probe (may move north if a gap opens)
    if map_id() != 0:
        print('left overworld at', pos(c), 'map', map_id(), flush=True)
        break
    if not field_ok():
        continue
    cur = pos(c)
    dx, dy = cur[0] - last[0], cur[1] - last[1]
    if (dx * dx + dy * dy) >= 128 * 128:
        dump(f'{di:02d}', f'east trek, iter {i}')
        last = pos(c)
        di += 1
        if di > 8:
            break
    if cur[0] > 3400:
        print('reached x>3400', flush=True)
        break
print('end pos', pos(c), 'battles', battles, flush=True)
c.call(cmd='savestate_save', path=f'{STATES}/chunk_east_end.state')
c.shot(f'{CAP}/chunkE_end.png')
print('DONE')
