#!/usr/bin/env python3
"""Trace #5, experiment 4: full-ring capture at the battle-entry flip.

Mirrors entry_trace2's pacing (5-frame substeps, RIGHT/LEFT legs).
After every leg, dumps VRAM 0x0800 and records its diff vs the known
battle map; the leg where the diff drops to 0 has its ring saved in
full (all event kinds) for offline analysis.
"""
import sys, json
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
from tcp_drive import Client

STATES = '/home/hatch/workspace/bof-drive-assessment/tools/states'
OUT = '/home/hatch/workspace/bof-drive-assessment/tools/trace5'
BATTLE_MAP = open('/home/hatch/workspace/bof-drive-assessment/tools/trace3/entryproof/vram.bin', 'rb').read()[0x800:0x1000]


def map_id(c):
    d = bytes.fromhex(c.call(cmd='read_iwram', addr=0x03002484, len=2)['data'])
    return d[0] | (d[1] << 8)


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
    r = c.call(cmd='savestate_load', path=f'{STATES}/bof1r_field_spot.state')
    print('load:', r, flush=True)
    c.run(30)
    assert map_id(c) == 0
    seen = set()

    def pull_new():
        r = c.call(cmd='runtime_trace', max=4096)
        new = []
        for e in r['entries']:
            if e['seq'] not in seen:
                seen.add(e['seq'])
                new.append(e)
        return new

    pull_new()
    prev = diffn(vram(c, 0x0800, 0x800), BATTLE_MAP)
    print(f'start diff={prev}/2048', flush=True)
    for leg in range(160):
        if c.io()['dispcnt'] == 0x3F00:
            break
        bit = 0x010 if leg % 2 == 0 else 0x020
        v = 0x3FF & ~bit
        left = 200 + (leg % 5) * 37
        leg_events = []
        while left > 0:
            s = min(5, left)
            c.call(cmd='set_keyinput', value=v)
            c.call(cmd='run_frames', n=s, value=v)
            left -= s
            leg_events += pull_new()
            if c.io()['dispcnt'] == 0x3F00:
                break
        c.call(cmd='set_keyinput', value=0x3FF)
        d = diffn(vram(c, 0x0800, 0x800), BATTLE_MAP)
        print(f'leg {leg}: dispcnt={hex(c.io()["dispcnt"])} diff={d}/2048 new_events={len(leg_events)}', flush=True)
        if d != prev:
            json.dump(leg_events, open(f'{OUT}/leg{leg}_diff{prev}_to_{d}.json', 'w'))
            print(f'  saved ring for leg {leg} (diff {prev} -> {d})', flush=True)
        prev = d
        if c.io()['dispcnt'] == 0x3F00:
            # capture a couple more rings right after the flip
            for k in range(3):
                c.run(5)
                ev = pull_new()
                json.dump(ev, open(f'{OUT}/postflip_{k}.json', 'w'))
                print(f'  postflip {k}: {len(ev)} events, diff={diffn(vram(c, 0x0800, 0x800), BATTLE_MAP)}/2048', flush=True)
            break


if __name__ == '__main__':
    main()
