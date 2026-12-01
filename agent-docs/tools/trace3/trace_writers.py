#!/usr/bin/env python3
"""Trace who writes the BG staging area 0x02019FC0..0x0201C000 during a
battle-exit scene reload (and, second sample, during nothing else).
Uses the framework trace ring via TCP `runtime_trace` (kind 4 = mem write).
"""
import sys, struct, json
from collections import Counter, defaultdict
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
from tcp_drive import Client

STATES = '/home/hatch/workspace/bof-drive-assessment/tools/states'
STAGE_LO, STAGE_HI = 0x02019FC0, 0x0201C000
GRID_LO, GRID_HI = 0x02005810, 0x02006291
DMA_LO, DMA_HI = 0x040000D4, 0x040000E4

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

def pull_trace(c):
    r = c.call(cmd='runtime_trace', max=4096)
    assert r.get('ok'), r
    return r['entries']

def report(entries, label):
    stage = [e for e in entries if e['kind'] == 4 and STAGE_LO <= e['addr'] < STAGE_HI]
    grid = [e for e in entries if e['kind'] == 4 and GRID_LO <= e['addr'] < GRID_HI]
    dma = [e for e in entries if e['kind'] == 4 and DMA_LO <= e['addr'] < DMA_HI]
    print(f'== {label}: total {len(entries)} entries; staging writes {len(stage)}, grid writes {len(grid)}, DMA-reg writes {len(dma)}')
    for name, lst in (('STAGING', stage), ('GRID', grid)):
        pcs = Counter(e['pc'] for e in lst)
        print(f'-- {name} writer PCs:')
        for pc, n in pcs.most_common(20):
            print(f'   pc=0x{pc:08X} x{n}')
        # sample contexts per top pc: registers may hold ROM source pointers
        seen = set()
        for e in lst:
            if e['pc'] in seen:
                continue
            seen.add(e['pc'])
            regs = ' '.join(f'r{i}=0x{e[k]:08X}' for i, k in enumerate(
                ('r0', 'r1', 'r2', 'r3', 'r4', 'r5')))
            print(f'   ctx pc=0x{e["pc"]:08X} addr=0x{e["addr"]:08X} val=0x{e["value"]:04X} w={e["aux"]} {regs} lr=0x{e["r14"]:08X}')
    print('-- DMA3 reg writes (SAD/DAD/CNT in order):')
    for e in dma[-40:]:
        print(f'   pc=0x{e["pc"]:08X} addr=0x{e["addr"]:08X} val=0x{e["value"]:08X}')
    sys.stdout.flush()

def main():
    c = Client(8943)
    print(c.call(cmd='ping'), flush=True)
    c.call(cmd='savestate_load', path=f'{STATES}/bof1r_field_spot.state')
    c.run(30)
    ok = trigger_battle(c)
    print('battle triggered:', ok, flush=True)
    assert ok
    # win: mash A in small steps; the moment we leave battle, grab the ring
    won = False
    for i in range(400):
        if not in_battle(c):
            won = True
            break
        hold(c, 0x001, 10)
        c.run(30)
    print('battle exited:', won, flush=True)
    c.run(10)
    entries = pull_trace(c)
    report(entries, 'battle-exit reload (10 frames after exit)')
    # second sample a bit later for the tail of the reload
    c.run(120)
    entries = pull_trace(c)
    report(entries, 'battle-exit reload (+120 frames)')

if __name__ == '__main__':
    main()
