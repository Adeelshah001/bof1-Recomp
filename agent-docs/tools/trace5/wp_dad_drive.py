#!/usr/bin/env python3
"""Trace #5, experiment 5: DAD watchpoint drive.

The rig was started with
  GBARECOMP_ABORT_ON_MEM_WRITE_ADDR=0x040000D8
  GBARECOMP_ABORT_ON_MEM_WRITE_VALUE=0x06000800
so it aborts (with a trace dump in its log) the first time any code
writes the value 0x06000800 into the DMA destination register.
Pace from the field-spot state into a battle; report whether the
rig died (watchpoint fired) or the battle started clean.
"""
import sys
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
from tcp_drive import Client

STATES = '/home/hatch/workspace/bof-drive-assessment/tools/states'
BATTLE_MAP = open('/home/hatch/workspace/bof-drive-assessment/tools/trace3/entryproof/vram.bin', 'rb').read()[0x800:0x1000]


def vram(c, addr, n):
    out = b''
    while len(out) < n:
        out += bytes.fromhex(c.call(cmd='read_vram', addr=addr + len(out), len=min(0x2000, n - len(out)))['data'])
    return out


def diffn(a, b):
    return sum(1 for i in range(min(len(a), len(b))) if a[i] != b[i])


def main():
    c = Client(8943)
    print(c.call(cmd='ping'), flush=True)
    c.call(cmd='savestate_load', path=f'{STATES}/bof1r_field_spot.state')
    c.run(30)
    for leg in range(160):
        try:
            dc = c.io()['dispcnt']
        except Exception as e:
            print(f'leg {leg}: rig unreachable ({e}) - watchpoint likely fired', flush=True)
            return
        if dc == 0x3F00:
            print(f'leg {leg}: battle started, watchpoint did NOT fire', flush=True)
            print('vram0800 diff:', diffn(vram(c, 0x0800, 0x800), BATTLE_MAP), flush=True)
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
        print(f'leg {leg} done, diff={diffn(vram(c, 0x0800, 0x800), BATTLE_MAP)}/2048', flush=True)
    print('no battle in 160 legs', flush=True)


if __name__ == '__main__':
    main()
