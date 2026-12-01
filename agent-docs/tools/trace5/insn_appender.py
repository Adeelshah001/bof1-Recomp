#!/usr/bin/env python3
"""Trace #5, experiment 7 (v3): insn-fingerprint the appender's source.

Ring armed from launch (GBARECOMP_INSN_TRACE=1), holds the last ~8M
instructions, so fp_save must fire the moment the battle transition
starts. Pacing copied from battle_entry_trace.py: alternate
RIGHT/LEFT every 40 frames in 5-frame sub-steps (the field-spot
state is boxed in; holding one direction never steps).
Flip detector: DISPCNT == 0x3F00 or BG2 diff drop.
"""
import sys
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
from tcp_drive import Client

STATES = '/home/hatch/workspace/bof-drive-assessment/tools/states'
EP = '/home/hatch/workspace/bof-drive-assessment/tools/trace3/entryproof/vram.bin'
OUT = '/home/hatch/workspace/bof-drive-assessment/tools/trace5/fp_appender.csv'


def vram800(c):
    return bytes.fromhex(c.call(cmd='read_vram', addr=0x800, len=0x800)['data'])


def diffb(a, b):
    return sum(1 for x, y in zip(a, b) if x != y)


def main():
    target = open(EP, 'rb').read()[0x800:0x1000]
    c = Client(8943)
    print(c.call(cmd='ping'), flush=True)
    c.call(cmd='savestate_load', path=f'{STATES}/bof1r_field_spot.state')
    c.run(30)
    prev = diffb(vram800(c), target)
    print('start diff:', prev, 'dispcnt:', hex(c.io()['dispcnt']), flush=True)
    for step in range(200):
        if c.io()['dispcnt'] == 0x3F00:
            print('dispcnt flip at step', step, flush=True)
            print(c.call(cmd='fp_save', path=OUT), flush=True)
            return
        bit = 0x010 if step % 2 == 0 else 0x020
        v = 0x3FF & ~bit
        left = 40
        while left > 0:
            s = min(5, left)
            c.call(cmd='set_keyinput', value=v)
            c.call(cmd='run_frames', n=s, value=v)
            left -= s
            d = diffb(vram800(c), target)
            if d < prev:
                print(f'diff drop at step {step}: {prev} -> {d}', flush=True)
                print(c.call(cmd='fp_save', path=OUT), flush=True)
                return
            prev = d
    print('no battle in 200 steps', flush=True)


if __name__ == '__main__':
    main()
