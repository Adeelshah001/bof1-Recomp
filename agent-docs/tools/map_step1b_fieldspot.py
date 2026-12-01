#!/usr/bin/env python3
"""Step 1-2 (field spot): dumps at A (load), B (+48 RIGHT), C (LEFT to west wall)."""
import sys, struct, json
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
    return x >> 16, y >> 16

def hold(bit, n):
    v = 0x3FF & ~bit
    c.call(cmd='set_keyinput', value=v)
    c.call(cmd='run_frames', n=n, value=v)
    c.call(cmd='set_keyinput', value=0x3FF)

def dump(tag, vram=False):
    ew = read_all('read_ewram', 0x40000)
    iw = read_all('read_iwram', 0x8000)
    open(f'{CAP}/mapf_ewram_{tag}.bin', 'wb').write(ew)
    open(f'{CAP}/mapf_iwram_{tag}.bin', 'wb').write(iw)
    if vram:
        open(f'{CAP}/mapf_vram_{tag}.bin', 'wb').write(read_all('read_vram', 0x18000))
    io = c.io()
    print(f'dump {tag}: pos={pos()} hofs={io["hofs"]} vofs={io["vofs"]} bgcnt={[hex(x) for x in io["bgcnt"]]} dispcnt={hex(io["dispcnt"])}', flush=True)

c.call(cmd='savestate_load', path=f'{STATES}/bof1r_field_spot.state')
c.call(cmd='set_keyinput', value=0x3FF)
c.run(20)
dump('a', vram=True)
hold(0x010, 600)   # RIGHT to wall
c.run(20)
dump('b', vram=True)
hold(0x020, 1200)  # LEFT to west wall
c.run(20)
dump('c')
hold(0x080, 600)   # DOWN to wall
c.run(20)
dump('d')
print('DONE', flush=True)
