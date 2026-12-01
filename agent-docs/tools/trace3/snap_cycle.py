#!/usr/bin/env python3
"""Snapshot the BG staging area across a battle cycle at the field spot.
Saves dumps under trace3/snaps/ for offline ROM byte-search + diffing."""
import sys, os
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
from tcp_drive import Client

STATES = '/home/hatch/workspace/bof-drive-assessment/tools/states'
OUT = '/home/hatch/workspace/bof-drive-assessment/tools/trace3/snaps'
os.makedirs(OUT, exist_ok=True)
STAGE = 0x02019FC0
SIZE = 0x8000

def read_ew(c, addr, total):
    out = b''
    while len(out) < total:
        r = c.call(cmd='read_ewram', addr=addr + len(out), len=min(0x2000, total - len(out)))
        assert r.get('ok'), r
        out += bytes.fromhex(r['data'])
    return out

def snap(c, tag):
    b = read_ew(c, STAGE, SIZE)
    open(f'{OUT}/{tag}.bin', 'wb').write(b)
    nz = sum(1 for i in range(0, SIZE, 2) if b[i:i+2] != b'\0\0')
    print(f'snap {tag}: nonzero u16 = {nz}', flush=True)
    return b

def hold(c, bit, n):
    v = 0x3FF & ~bit
    c.call(cmd='set_keyinput', value=v)
    c.call(cmd='run_frames', n=n, value=v)
    c.call(cmd='set_keyinput', value=0x3FF)

def in_battle(c):
    return c.io()['dispcnt'] == 0x3F00

def trigger_battle(c, max_legs=160):
    for leg in range(max_legs):
        if in_battle(c):
            return True
        bit = 0x010 if leg % 2 == 0 else 0x020
        hold(c, bit, 200 + (leg % 5) * 37)
        if in_battle(c):
            return True
    return in_battle(c)

def win_battle(c):
    for i in range(400):
        if not in_battle(c):
            c.run(30)
            return True
        hold(c, 0x001, 10)
        c.run(30)
    return not in_battle(c)

def main():
    c = Client(8943)
    print(c.call(cmd='ping'), flush=True)
    c.call(cmd='savestate_load', path=f'{STATES}/bof1r_field_spot.state')
    c.run(30)
    snap(c, 'field')
    assert trigger_battle(c)
    snap(c, 'battle1_entry')
    c.run(400)
    snap(c, 'battle1_settled')
    assert win_battle(c)
    c.run(30)
    snap(c, 'after_exit1')
    # second battle from the reloaded scene: does the ground differ?
    assert trigger_battle(c)
    snap(c, 'battle2_entry')
    c.run(400)
    snap(c, 'battle2_settled')
    assert win_battle(c)
    c.run(30)
    snap(c, 'after_exit2')
    print('done', flush=True)

if __name__ == '__main__':
    main()
