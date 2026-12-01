#!/usr/bin/env python3
"""JOB 1: chunk-boundary watch. From the shrine pocket, replay the BFS
path to the northern bank (2616,2352), then walk a long straight line
NORTH (fallback WEST), dumping full EWRAM every ~8 tiles. Dumps:
captures/chunk_ewram_NN.bin + chunk_walk_log.json. Port 8942."""
import sys, struct, json, os
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
from tcp_drive import Client
from map_battle import hold, pos, in_battle, win_battle, read_all, CAP, STATES

DOWN, UP, LEFT, RIGHT = 0x080, 0x040, 0x020, 0x010
c = Client(8942)

def map_id():
    return struct.unpack_from('<I', c.iwram(0x2484, 4), 0)[0]

def dump_ewram(tag):
    data = read_all(c, 'read_ewram', 0x40000)
    path = f'{CAP}/chunk_{tag}.bin'
    open(path, 'wb').write(data)
    return path

# --- get to the northern bank ---
c.call(cmd='savestate_load', path=f'{STATES}/nav_pocket.state')
c.call(cmd='set_keyinput', value=0x3FF)
c.run(90)
PATH = [0x20, 0x40, 0x20, 0x20, 0x40, 0x20, 0x40, 0x40, 0x40]  # to (2616,2352)
for bit in PATH:
    hold(c, bit, 16)
    if in_battle(c):
        print('battle during approach, win:', win_battle(c), flush=True)
print('approach end pos', pos(c), 'map', map_id(), flush=True)
c.shot(f'{CAP}/chunk_start.png')
c.call(cmd='savestate_save', path=f'{STATES}/nav_north.state')
print('saved nav_north.state', flush=True)

log = []
def record(tag, note):
    p = pos(c)
    path = dump_ewram(tag)
    log.append({'tag': tag, 'pos': p, 'map': map_id(), 'note': note, 'file': path})
    print(f'dump {tag}: pos {p} map {map_id()} ({note})', flush=True)
    json.dump(log, open(f'{CAP}/chunk_walk_log.json', 'w'), indent=1)

record('ewram_00', 'start of straight walk')

# --- straight-line walk with dumps every ~8 tiles (128 px) ---
heading = UP
side_alt = [LEFT, RIGHT]
side_i = 0
total_progress = 0
stall_legs = 0
for leg in range(1, 9):
    start = pos(c)
    battled = False
    blocked_holds = 0
    holds = 0
    while holds < 40:
        cur = pos(c)
        along = (start[1] - cur[1]) if heading == UP else (start[0] - cur[0])
        if along >= 128:
            break
        p0 = pos(c)
        hold(c, heading, 16)
        holds += 1
        if in_battle(c):
            battled = True
            ok = win_battle(c)
            print(f'  leg {leg}: battle, win={ok}', flush=True)
        p1 = pos(c)
        gain = (p0[1] - p1[1]) if heading == UP else (p0[0] - p1[0])
        if gain <= 0:
            blocked_holds += 1
            if blocked_holds >= 2:
                s = side_alt[side_i % 2]; side_i += 1
                hold(c, s, 16)
                if in_battle(c):
                    battled = True; win_battle(c)
                blocked_holds = 0
        else:
            blocked_holds = 0
    end = pos(c)
    net = (start[1] - end[1]) if heading == UP else (start[0] - end[0])
    total_progress += max(net, 0)
    print(f'leg {leg}: {start} -> {end} net {net}px heading {"N" if heading == UP else "W"} battled={battled}', flush=True)
    record(f'ewram_{leg:02d}', f'after leg {leg}, net {net}px, battled={battled}')
    if map_id() != 0:
        print('left the overworld! map', map_id(), flush=True)
        break
    if net < 32:
        stall_legs += 1
        if stall_legs == 1 and heading == UP:
            heading = LEFT
            print('heading switch: NORTH stalled -> WEST', flush=True)
        elif stall_legs >= 2:
            print('stalled twice; stopping walk', flush=True)
            break
    else:
        stall_legs = 0

print('total straight-line progress px:', total_progress, '= tiles:', total_progress / 16)
c.shot(f'{CAP}/chunk_end.png')
print('DONE')
