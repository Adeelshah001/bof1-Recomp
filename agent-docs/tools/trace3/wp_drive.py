#!/usr/bin/env python3
"""Drive the watchpoint rig: report which phase trips the abort."""
import sys
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
from tcp_drive import Client

STATES = '/home/hatch/workspace/bof-drive-assessment/tools/states'

def hold(c, bit, n):
    v = 0x3FF & ~bit
    c.call(cmd='set_keyinput', value=v)
    c.call(cmd='run_frames', n=n, value=v)
    c.call(cmd='set_keyinput', value=0x3FF)

def in_battle(c):
    return c.io()['dispcnt'] == 0x3F00

def alive(c):
    try:
        r = c.call(cmd='ping')
        return bool(r.get('ok'))
    except Exception:
        return False

def main():
    c = Client(8943)
    print('ping:', c.call(cmd='ping'), flush=True)
    c.call(cmd='savestate_load', path=f'{STATES}/bof1r_field_spot.state')
    c.run(30)
    # phase 1: idle in field
    for i in range(6):
        c.run(60)
        if not alive(c):
            print(f'TRIPPED during idle chunk {i}', flush=True); return
    print('phase 1 idle: alive', flush=True)
    # phase 2: pace until battle
    for leg in range(160):
        if not alive(c):
            print(f'TRIPPED during pacing leg {leg} (pre-check)', flush=True); return
        if in_battle(c):
            break
        bit = 0x010 if leg % 2 == 0 else 0x020
        try:
            hold(c, bit, 200 + (leg % 5) * 37)
        except Exception as e:
            print(f'TRIPPED during pacing leg {leg}: {e}', flush=True); return
        if not alive(c):
            print(f'TRIPPED during pacing leg {leg} (post-check)', flush=True); return
        if in_battle(c):
            break
    print('in battle:', in_battle(c), 'alive:', alive(c), flush=True)
    if not alive(c):
        return
    # phase 3: win the battle
    for i in range(400):
        try:
            if not in_battle(c):
                break
            hold(c, 0x001, 10)
            c.run(30)
        except Exception as e:
            print(f'TRIPPED during win loop iter {i}: {e}', flush=True); return
        if not alive(c):
            print(f'TRIPPED during win loop iter {i} (post-check), in_battle was clearing', flush=True); return
    print('after win: in_battle:', in_battle(c) if alive(c) else 'dead', 'alive:', alive(c), flush=True)
    if alive(c):
        c.run(120)
        print('still alive after +120 frames — watchpoint never tripped', flush=True)

if __name__ == '__main__':
    main()
