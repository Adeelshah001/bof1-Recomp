#!/usr/bin/env python3
"""Trace #5, experiment 6: catch the scene-record filler.

Rig armed with ABORT_ON_MEM_WRITE_ADDR=0x030023E8 (scene record +8).
Loads the world state (Drogen) and idles a few frames first (to flush
any stale-state writes), then walks DOWN out of town. Reports when
the rig dies.
"""
import sys
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
from tcp_drive import Client

STATES = '/home/hatch/workspace/bof-drive-assessment/tools/states'


def map_id(c):
    d = bytes.fromhex(c.call(cmd='read_iwram', addr=0x03002484, len=2)['data'])
    return d[0] | (d[1] << 8)


def main():
    c = Client(8943)
    print(c.call(cmd='ping'), flush=True)
    c.call(cmd='savestate_load', path=f'{STATES}/bof1r_world.state')
    try:
        c.run(30)
        print('survived load+30f, MAP_ID:', map_id(c), flush=True)
        v = 0x3FF & ~0x080
        for step in range(40):
            c.call(cmd='set_keyinput', value=v)
            c.call(cmd='run_frames', n=8, value=v)
            print(f'step {step}: MAP_ID={map_id(c)}', flush=True)
            if map_id(c) == 0:
                print('arrived overworld without abort', flush=True)
                return
        print('no transition in 40 steps', flush=True)
    except Exception as e:
        print(f'rig died: {e} - watchpoint fired', flush=True)


if __name__ == '__main__':
    main()
