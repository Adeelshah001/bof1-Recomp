#!/usr/bin/env python3
"""Battle trigger + capture helpers for the field spot; __main__ = baseline."""
import sys, struct
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
from tcp_drive import Client

CAP = '/home/hatch/workspace/bof-drive-assessment/assets/battle-backgrounds/captures'
STATES = '/home/hatch/workspace/bof-drive-assessment/tools/states'

def read_all(c, cmd, total):
    out = b''
    while len(out) < total:
        r = c.call(cmd=cmd, addr=len(out), len=min(0x2000, total - len(out)))
        assert r.get('ok'), r
        out += bytes.fromhex(r['data'])
    return out

def pos(c):
    b = c.iwram(0x2AB0, 8)
    x, y = struct.unpack_from('<II', b, 0)
    return x >> 16, y >> 16

def hold(c, bit, n):
    v = 0x3FF & ~bit
    c.call(cmd='set_keyinput', value=v)
    c.call(cmd='run_frames', n=n, value=v)
    c.call(cmd='set_keyinput', value=0x3FF)

def in_battle(c):
    return c.io()['dispcnt'] == 0x3F00

def trigger_battle(c, max_legs=160):
    """Pace LEFT/RIGHT across the bridge strip until a battle starts."""
    for leg in range(max_legs):
        if in_battle(c):
            return True
        bit = 0x010 if leg % 2 == 0 else 0x020  # RIGHT, LEFT, ...
        hold(c, bit, 200 + (leg % 5) * 37)      # vary leg length -> vary the roll
        if in_battle(c):
            return True
    return in_battle(c)

def win_battle(c):
    for i in range(300):
        if not in_battle(c):
            c.run(60)
            return True
        hold(c, 0x001, 10)  # A (must go through set_keyinput or input is ignored)
        c.run(60)
    return not in_battle(c)

def bank3_of(c):
    pal = read_all(c, 'read_pal', 0x400)
    return [struct.unpack_from('<H', pal, 96 + i * 2)[0] for i in range(16)]

def capture_battle(c, tag):
    # settle past the fade; verify the palette is stable (mid-fade reads +5)
    c.run(500)
    prev = bank3_of(c)
    for _ in range(6):
        c.run(200)
        now = bank3_of(c)
        if now == prev:
            break
        prev = now
    print(f'capture {tag}: palette stable: {now == prev}', flush=True)
    c.shot(f'{CAP}/mapbuf_{tag}.png')
    pal = read_all(c, 'read_pal', 0x400)
    open(f'{CAP}/mapbuf_{tag}_pal.bin', 'wb').write(pal)
    open(f'{CAP}/mapbuf_{tag}_vram.bin', 'wb').write(read_all(c, 'read_vram', 0x18000))
    bank3 = [struct.unpack_from('<H', pal, 96 + i * 2)[0] for i in range(16)]
    print(f'capture {tag}: bank3 = {[hex(v) for v in bank3]}', flush=True)
    return bank3

if __name__ == '__main__':
    c = Client(8941)
    c.call(cmd='savestate_load', path=f'{STATES}/bof1r_field_spot.state')
    c.call(cmd='set_keyinput', value=0x3FF)
    c.run(30)
    print('start pos', pos(c), flush=True)
    ok = trigger_battle(c)
    print('battle triggered:', ok, flush=True)
    if ok:
        capture_battle(c, 'baseline')
        print('win:', win_battle(c), 'pos after', pos(c), flush=True)
    print('DONE')
