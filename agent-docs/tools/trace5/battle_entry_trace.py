#!/usr/bin/env python3
"""Trace #5, experiment 3: when does VRAM 0x0800 become the battle map?

Loads bof1r_field_spot.state (overworld scene, MAP_ID 0), dumps
VRAM 0x0800 in the field, then paces RIGHT/LEFT in 5-frame steps to
trigger a battle, pulling the runtime trace ring at every step and
re-dumping VRAM 0x0800. Reports the step where the block's diff vs
the known battle map drops, plus every DMA/CPU write targeting
VRAM 0x06000800..0x06001000 around it.
"""
import sys, json
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
from tcp_drive import Client
from collections import Counter

STATES = '/home/hatch/workspace/bof-drive-assessment/tools/states'
OUT = '/home/hatch/workspace/bof-drive-assessment/tools/trace5'
BATTLE_MAP = open('/home/hatch/workspace/bof-drive-assessment/tools/trace3/entryproof/vram.bin', 'rb').read()[0x800:0x1000]
DMA_LO, DMA_HI = 0x040000B8, 0x040000E8
VM_LO, VM_HI = 0x06000800, 0x06001000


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
    print('MAP_ID:', map_id(c), 'dispcnt:', hex(c.io()['dispcnt']), flush=True)
    assert map_id(c) == 0
    blk = vram(c, 0x0800, 0x800)
    print(f'field VRAM 0x0800 vs battle map: {diffn(blk, BATTLE_MAP)}/2048', flush=True)

    seen = set()
    events = []

    def pull(tag):
        r = c.call(cmd='runtime_trace', max=4096)
        for e in r['entries']:
            if e['seq'] in seen:
                continue
            seen.add(e['seq'])
            if e['kind'] != 4:
                continue
            a = e['addr']
            if DMA_LO <= a < DMA_HI or VM_LO <= a < VM_HI:
                e['tag'] = tag
                events.append(e)

    pull(-1)
    events.clear()
    flipped_step = None
    for step in range(200):
        if c.io()['dispcnt'] == 0x3F00:
            flipped_step = step
            break
        bit = 0x010 if step % 2 == 0 else 0x020
        v = 0x3FF & ~bit
        left = 40
        while left > 0:
            s = min(5, left)
            c.call(cmd='set_keyinput', value=v)
            c.call(cmd='run_frames', n=s, value=v)
            left -= s
            pull(step)
            if c.io()['dispcnt'] == 0x3F00:
                break
        c.call(cmd='set_keyinput', value=0x3FF)
        if step % 4 == 0 or c.io()['dispcnt'] == 0x3F00:
            d = diffn(vram(c, 0x0800, 0x800), BATTLE_MAP)
            print(f'step {step}: dispcnt={hex(c.io()["dispcnt"])} vram0800 diff={d}/2048', flush=True)
        if c.io()['dispcnt'] == 0x3F00:
            flipped_step = step
            break
    print('flipped at step:', flipped_step, flush=True)
    # a few more pulls after the flip
    for k in range(6):
        c.run(5)
        pull(1000 + k)
    blk = vram(c, 0x0800, 0x800)
    print(f'in-battle VRAM 0x0800 vs battle map: {diffn(blk, BATTLE_MAP)}/2048', flush=True)

    print(f'\nevents captured: {len(events)}')
    # DMA triples of interest: DAD (reg 0xD8) value inside the map block, or CNT with big counts
    for e in events:
        a, v = e['addr'], e['value']
        if a == 0x040000D8 and VM_LO <= v < VM_HI:
            print(f"  MAP DMA DAD tag={e['tag']} pc=0x{e['pc']:08X} dad=0x{v:08X} lr=0x{e['r14']:08X} r0=0x{e['r0']:08X} r1=0x{e['r1']:08X} r2=0x{e['r2']:08X} r3=0x{e['r3']:08X}")
        elif VM_LO <= a < VM_HI:
            print(f"  CPU VRAM write tag={e['tag']} pc=0x{e['pc']:08X} addr=0x{a:08X} val=0x{v:08X}")
    print('\nDMA-reg writer PCs:', Counter(hex(e['pc']) for e in events if DMA_LO <= e['addr'] < DMA_HI).most_common(12))
    print('CPU->map-block writer PCs:', Counter(hex(e['pc']) for e in events if VM_LO <= e['addr'] < VM_HI).most_common(12))
    json.dump(events, open(f'{OUT}/battle_entry_trace.json', 'w'))


if __name__ == '__main__':
    main()
