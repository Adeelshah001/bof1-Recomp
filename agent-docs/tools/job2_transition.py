#!/usr/bin/env python3
"""JOB 2 (v2): retest the 0x02018C00..0x02019150 field WITH a map
transition. IDENTICAL frame inputs in both modes:
  load nav_pocket.state -> [edit: fill 0x02 | ctrl: write back original]
  -> Drogen round trip (trigger: from spawn L,L,R,R then DOWN; exit:
  DOWN xN) -> BFS path replay (plain 16f holds, as recorded) to the
  bridge west end (2568,2428) -> trigger_battle pacing -> capture.
v1 failed to trigger a battle: it paced along the pocket's south row,
an encounter-free zone; battles live on the bridge/north bank.
Usage: job2_transition.py edit|ctrl   (port 8942)"""
import sys, struct, json
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
from tcp_drive import Client
from map_battle import hold, pos, in_battle, win_battle, read_all, capture_battle, trigger_battle, CAP, STATES

MODE = sys.argv[1]
assert MODE in ('edit', 'ctrl')
DOWN, UP, LEFT, RIGHT = 0x080, 0x040, 0x020, 0x010
START, END = 0x02018C00, 0x02019150
c = Client(8942)
transit_battles = 0

def map_id():
    return struct.unpack_from('<I', c.iwram(0x2484, 4), 0)[0]

def field_bytes():
    ew = read_all(c, 'read_ewram', 0x40000)
    return ew[START - 0x02000000:END - 0x02000000]

def hist(b):
    h = {}
    for v in b:
        h[v] = h.get(v, 0) + 1
    return dict(sorted(h.items()))

def write_field(data):
    addr = START
    i = 0
    while addr < END:
        n = min(0x200, END - addr)
        r = c.call(cmd='write_mem', addr=addr, hex=data[i:i + n].hex())
        assert r.get('ok'), r
        addr += n
        i += n

def step(bit, frames):
    global transit_battles
    hold(c, bit, frames)
    if in_battle(c):
        transit_battles += 1
        print('  battle during transit! win:', win_battle(c), flush=True)

c.call(cmd='savestate_load', path=f'{STATES}/nav_pocket.state')
c.call(cmd='set_keyinput', value=0x3FF)
c.run(90)
print(f'[{MODE}] start pos {pos(c)} map {map_id()}', flush=True)

orig = field_bytes()
print(f'[{MODE}] field before: hist {hist(orig)}', flush=True)

if MODE == 'edit':
    write_field(bytes([0x02]) * (END - START))
else:
    write_field(orig)
after = field_bytes()
print(f'[{MODE}] field after write: hist {hist(after)}', flush=True)
if MODE == 'edit':
    assert all(v == 0x02 for v in after), 'edit did not stick'

# --- transition round trip: pocket -> Drogen -> pocket ---
for bit in (LEFT, LEFT, RIGHT, RIGHT):
    step(bit, 8)
print(f'[{MODE}] pre-trigger pos {pos(c)} map {map_id()}', flush=True)
step(DOWN, 8)
print(f'[{MODE}] after trigger: pos {pos(c)} map {map_id()}', flush=True)
assert map_id() == 1, 'did not enter Drogen'
in_town = field_bytes()
print(f'[{MODE}] field inside Drogen: hist {hist(in_town)}', flush=True)
for i in range(12):
    if map_id() == 0:
        break
    step(DOWN, 16)
print(f'[{MODE}] after exit: pos {pos(c)} map {map_id()}', flush=True)
assert map_id() == 0, 'did not exit Drogen'
back = field_bytes()
print(f'[{MODE}] field after round trip: hist {hist(back)}', flush=True)
print(f'[{MODE}] field == original after round trip: {back == orig}', flush=True)
print(f'[{MODE}] edit survived round trip: {back == after and MODE == "edit"}', flush=True)

# --- waypoint-follow to the north bank (2616,2352). Blind paths stop
# reproducing after the town round trip (eaten/shifted steps), so steer
# by position feedback. Waypoints trace the BFS corridor. ---
c.run(120)  # settle after the transition
WAYPOINTS = [(2684, 2492), (2668, 2476), (2636, 2444), (2616, 2380), (2616, 2352)]
for wx, wy in WAYPOINTS:
    for _ in range(40):
        x, y = pos(c)
        if abs(x - wx) <= 10 and abs(y - wy) <= 10:
            break
        if abs(wx - x) >= abs(wy - y):
            step(RIGHT if wx > x else LEFT, 16)
        else:
            step(DOWN if wy > y else UP, 16)
    print(f'[{MODE}] waypoint ({wx},{wy}): at {pos(c)}', flush=True)
print(f'[{MODE}] at north bank: pos {pos(c)} map {map_id()} transit battles {transit_battles}', flush=True)

# --- deterministic pacing battle + capture ---
ok = trigger_battle(c)
print(f'[{MODE}] battle triggered: {ok}', flush=True)
if ok:
    bank3 = capture_battle(c, f'job2_{MODE}')
    print(f'[{MODE}] bank3: {[hex(v) for v in bank3]}', flush=True)
    print(f'[{MODE}] win:', win_battle(c), flush=True)
print('DONE')
