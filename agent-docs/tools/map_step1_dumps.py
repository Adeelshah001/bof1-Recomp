#!/usr/bin/env python3
"""Step 1-2: load overworld state, dump RAM at A, walk 4 tiles R (B), 4 more (C)."""
import sys, struct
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

def pos():
    b = c.iwram(0x2AB0, 8)
    x, y = struct.unpack_from('<II', b, 0)
    return x >> 16, y >> 16, x & 0xFFFF, y & 0xFFFF

def map_id():
    return struct.unpack('<H', c.iwram(0x2484, 2))[0]

def in_battle():
    return c.io()['dispcnt'] == 0x3F00

def win_battle(tag):
    for i in range(300):
        if not in_battle():
            print(f'  battle won ({tag}) after {i} presses', flush=True)
            c.run(60)
            return True
        c.run(10, 'A'); c.run(50)
    print('  !! could not win battle', tag, flush=True)
    return False

def dump(tag, vram=False):
    ew = read_all('read_ewram', 0x40000)
    iw = read_all('read_iwram', 0x8000)
    open(f'{CAP}/map_ewram_{tag}.bin', 'wb').write(ew)
    open(f'{CAP}/map_iwram_{tag}.bin', 'wb').write(iw)
    if vram:
        vr = read_all('read_vram', 0x18000)
        open(f'{CAP}/map_vram_{tag}.bin', 'wb').write(vr)
    print(f'dump {tag}: ewram {len(ew)} iwram {len(iw)}' + (' vram ' + str(0x18000) if vram else ''), flush=True)

def hold(bit, n):
    v = 0x3FF & ~bit
    c.call(cmd='set_keyinput', value=v)
    c.call(cmd='run_frames', n=n, value=v)

def walk_right(tiles, tag):
    x0, y0, _, _ = pos()
    target = x0 + tiles * 64
    print(f'walk {tag}: start x={x0} y={y0} target x={target}', flush=True)
    frames = 0
    while frames < 4000:
        if in_battle():
            if not win_battle(tag):
                return False
        hold(0x010, 16)  # RIGHT
        frames += 16
        x, y, xf, yf = pos()
        if x >= target:
            print(f'  reached x={x} (frac {xf}) y={y} after {frames} frames', flush=True)
            c.call(cmd='set_keyinput', value=0x3FF)
            c.run(30)
            return True
    print('  !! walk timed out', pos(), flush=True)
    return False

print('ping:', c.call(cmd='ping'), flush=True)
print('load:', c.call(cmd='savestate_load', path=f'{STATES}/bof1r_overworld.state'), flush=True)
c.call(cmd='set_keyinput', value=0x3FF)
c.run(30)
print('pos A:', pos(), 'map_id:', map_id(), 'dispcnt:', hex(c.io()['dispcnt']), flush=True)
dump('a', vram=True)
assert walk_right(4, 'A->B')
print('pos B:', pos(), 'map_id:', map_id(), flush=True)
dump('b')
assert walk_right(4, 'B->C')
print('pos C:', pos(), 'map_id:', map_id(), flush=True)
dump('c')
print('DONE', flush=True)
