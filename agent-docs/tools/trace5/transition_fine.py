#!/usr/bin/env python3
"""Trace #5, experiment 2: frame-by-frame trace across the Drogen exit.

Reloads the world state, then walks DOWN one frame at a time, pulling
the runtime trace ring after every frame. Logs per frame: MAP_ID and
the VRAM 0x0800 block's diff vs the known battle map. Accumulates all
DMA-register writes (0x040000B8..0x040000E8) and all direct CPU writes
to VRAM, so the exact frame (and PC) that builds the battle map can
be identified.
"""
import sys, json, struct
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
from tcp_drive import Client
from collections import Counter

STATES = '/home/hatch/workspace/bof-drive-assessment/tools/states'
OUT = '/home/hatch/workspace/bof-drive-assessment/tools/trace5'
BATTLE_MAP = open('/home/hatch/workspace/bof-drive-assessment/tools/trace3/entryproof/vram.bin', 'rb').read()[0x800:0x1000]
DMA_LO, DMA_HI = 0x040000B8, 0x040000E8
VM_LO, VM_HI = 0x06000000, 0x06018000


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
    r = c.call(cmd='savestate_load', path=f'{STATES}/bof1r_world.state')
    print('load:', r, flush=True)
    c.run(30)
    assert map_id(c) == 1
    seen = set()
    dma_events, vram_writes = [], []

    def pull(frame):
        r = c.call(cmd='runtime_trace', max=4096)
        for e in r['entries']:
            if e['seq'] in seen:
                continue
            seen.add(e['seq'])
            if e['kind'] != 4:
                continue
            e['frame_tag'] = frame
            if DMA_LO <= e['addr'] < DMA_HI:
                dma_events.append(e)
            elif VM_LO <= e['addr'] < VM_HI:
                vram_writes.append(e)

    pull(-1)
    dma_events.clear(); vram_writes.clear()
    prev_diff = None
    v = 0x3FF & ~0x080  # DOWN
    for frame in range(240):
        c.call(cmd='set_keyinput', value=v)
        c.call(cmd='run_frames', n=1, value=v)
        pull(frame)
        if frame % 4 == 0 or map_id(c) == 0:
            d = diffn(vram(c, 0x0800, 0x800), BATTLE_MAP)
            mid = map_id(c)
            if d != prev_diff or mid == 0:
                print(f'frame {frame}: MAP_ID={mid} vram0800 diff vs battle map = {d}/2048', flush=True)
            prev_diff = d
            if mid == 0 and frame > 10:
                # keep going a few frames to catch post-flip work
                for extra in range(frame + 1, frame + 13):
                    c.call(cmd='set_keyinput', value=0x3FF)
                    c.call(cmd='run_frames', n=1, value=0x3FF)
                    pull(extra)
                    d = diffn(vram(c, 0x0800, 0x800), BATTLE_MAP)
                    print(f'frame {extra} (idle): MAP_ID={map_id(c)} vram0800 diff = {d}/2048', flush=True)
                break
    c.call(cmd='set_keyinput', value=0x3FF)
    print(f'\nDMA-reg writes: {len(dma_events)}')
    for e in dma_events:
        print(f"  f{e['frame_tag']:3d} pc=0x{e['pc']:08X} reg=0x{e['addr']:08X} val=0x{e['value']:08X} lr=0x{e['r14']:08X}")
    print(f'\ndirect VRAM writes: {len(vram_writes)}')
    for pc, n in Counter(e['pc'] for e in vram_writes).most_common(15):
        print(f'  pc=0x{pc:08X} x{n}')
    json.dump({'dma': dma_events, 'vram': vram_writes}, open(f'{OUT}/transition_fine.json', 'w'))


if __name__ == '__main__':
    main()
