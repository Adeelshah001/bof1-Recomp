#!/usr/bin/env python3
"""BFS the shrine-gate pocket (overworld spawn (2744,2492)) for an exit.
Nodes = exact (x,y); moves = 8-frame holds (1 tile). Each expansion reloads
nav_pocket.state and replays the path, so results are position-verified.
Usage: nav_bfs.py [max_expansions]"""
import sys, struct, json
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
from tcp_drive import Client
from map_battle import hold, pos, in_battle, win_battle, STATES

DOWN, UP, LEFT, RIGHT = 0x080, 0x040, 0x020, 0x010
DIRS = [(DOWN, 'D'), (UP, 'U'), (LEFT, 'L'), (RIGHT, 'R')]
MAXEXP = int(sys.argv[1]) if len(sys.argv) > 1 else 400
POCKET = f'{STATES}/nav_pocket.state'
c = Client(8942)

def map_id():
    return struct.unpack_from('<I', c.iwram(0x2484, 4), 0)[0]

def settle_battle():
    if in_battle(c):
        win_battle(c)

def replay(path):
    c.call(cmd='savestate_load', path=POCKET)
    c.call(cmd='set_keyinput', value=0x3FF)
    c.run(90)
    for bit in path:
        hold(c, bit, 16)
        settle_battle()
    return pos(c), map_id()

# build the pocket spawn state if run fresh: caller guarantees current
# position is the pocket spawn OR POCKET already exists.
import os
if not os.path.exists(POCKET):
    # navigate: world state -> Drogen -> down x5 (16f) -> pocket spawn
    c.call(cmd='savestate_load', path=f'{STATES}/bof1r_world.state')
    c.call(cmd='set_keyinput', value=0x3FF)
    c.run(300)
    for _ in range(12):
        if map_id() == 0:
            break
        hold(c, DOWN, 16)
    assert map_id() == 0 and pos(c) == (2744, 2492), (map_id(), pos(c))
    c.call(cmd='savestate_save', path=POCKET)
    print('saved pocket spawn state', flush=True)

start = replay([])
print('BFS start:', start, flush=True)
assert start == ((2744, 2492), 0), start

nodes = {(2744, 2492): []}          # pos -> path of bits
queue = [(2744, 2492)]
exits = []
expansions = 0
while queue and expansions < MAXEXP:
    node = queue.pop(0)
    path = nodes[node]
    for bit, name in DIRS:
        expansions += 1
        p, m = replay(path + [bit])
        if m != 0:
            exits.append((node, name, p, m))
            print(f'EXIT: from {node} via {name} -> pos {p} map {m}', flush=True)
            continue
        if p == node:
            continue  # blocked
        if p not in nodes:
            nodes[p] = path + [bit]
            queue.append(p)
            print(f'node {p} via {name} from {node} (path len {len(nodes[p])})', flush=True)
        if expansions >= MAXEXP:
            break

xs = [p[0] for p in nodes]; ys = [p[1] for p in nodes]
print(f'BFS done: {len(nodes)} nodes, {expansions} expansions')
print(f'x range {min(xs)}..{max(xs)}, y range {min(ys)}..{max(ys)}')
print('exits:', exits)
json.dump({'nodes': {f'{k[0]},{k[1]}': [hex(b) for b in v] for k, v in nodes.items()},
           'exits': [(list(a), b, list(cc), d) for a, b, cc, d in exits]},
          open('/home/hatch/workspace/bof-drive-assessment/tools/nav_bfs_result.json', 'w'), indent=1)
print('DONE')
