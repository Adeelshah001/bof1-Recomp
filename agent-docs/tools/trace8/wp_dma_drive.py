#!/usr/bin/env python3
"""Trace #8 Q2: catch the first battle-entry tile DMA (DAD=0x06004A00)
with the runtime trace ring armed; the abort dump names the issuer."""
import sys
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
from tcp_drive import Client

STATES = '/home/hatch/workspace/bof-drive-assessment/tools/states'

def main():
    c = Client(8943)
    print(c.call(cmd='ping'), flush=True)
    c.call(cmd='savestate_load', path=f'{STATES}/bof1r_field_spot.state')
    c.run(30)
    for leg in range(200):
        try:
            dc = c.io()['dispcnt']
        except Exception as e:
            print(f'leg {leg}: rig unreachable ({e}) - watchpoint fired', flush=True)
            return
        if dc == 0x3F00:
            print(f'leg {leg}: battle started, watchpoint did NOT fire', flush=True)
            return
        bit = 0x010 if leg % 2 == 0 else 0x020
        v = 0x3FF & ~bit
        left = 200 + (leg % 5) * 37
        while left > 0:
            s = min(5, left)
            try:
                c.call(cmd='set_keyinput', value=v)
                c.call(cmd='run_frames', n=s, value=v)
            except Exception as e:
                print(f'leg {leg}: rig died mid-leg ({e}) - watchpoint fired', flush=True)
                return
            left -= s
        c.call(cmd='set_keyinput', value=0x3FF)
    print('no battle in 200 legs', flush=True)

if __name__ == '__main__':
    main()
