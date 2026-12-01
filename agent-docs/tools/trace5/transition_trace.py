#!/usr/bin/env python3
"""Trace #5, experiment 1: catch the writer of the battle BG2 map
(VRAM 0x06000800..0x06001000) across a scene transition.

Loads bof1r_world.state (Drogen, MAP_ID 1), walks DOWN out of town
(transition to overworld, MAP_ID 0), pulling the runtime trace ring
after every small step and accumulating:
  - every write to the DMA3 registers (0x040000D4..0x040000DC)
  - every direct CPU write into VRAM 0x06000800..0x06001000
Then dumps VRAM 0x0800 immediately on arrival (before any walking),
after a few steps, and compares both against the known battle map.
"""
import sys, json
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
from tcp_drive import Client

STATES = '/home/hatch/workspace/bof-drive-assessment/tools/states'
OUT = '/home/hatch/workspace/bof-drive-assessment/tools/trace5'
BATTLE_MAP = open('/home/hatch/workspace/bof-drive-assessment/tools/trace3/entryproof/vram.bin', 'rb').read()[0x800:0x1000]

DMA_LO, DMA_HI = 0x040000D4, 0x040000E0
VM_LO, VM_HI = 0x06000800, 0x06001000


def map_id(c):
    r = c.call(cmd='read_iwram', addr=0x03002484, len=2)
    d = bytes.fromhex(r['data'])
    return d[0] | (d[1] << 8)


def pos(c):
    r = c.call(cmd='read_iwram', addr=0x03002AB0, len=8)
    d = bytes.fromhex(r['data'])
    import struct
    return struct.unpack('<II', d)


def vram(c, addr, n):
    out = b''
    while len(out) < n:
        r = c.call(cmd='read_vram', addr=addr + len(out), len=min(0x2000, n - len(out)))
        out += bytes.fromhex(r['data'])
    return out


def diffn(a, b):
    return sum(1 for i in range(min(len(a), len(b))) if a[i] != b[i])


def main():
    c = Client(8943)
    print(c.call(cmd='ping'), flush=True)
    r = c.call(cmd='savestate_load', path=f'{STATES}/bof1r_world.state')
    print('load:', r, flush=True)
    c.run(30)
    print('MAP_ID after load:', map_id(c), 'pos:', pos(c), flush=True)
    assert map_id(c) == 1, 'not in Drogen - load failed?'

    seen_seq = set()
    dma_events = []   # (pc, reg_off, value, regs...)
    vram_writes = []  # (pc, addr, value)

    def pull():
        r = c.call(cmd='runtime_trace', max=4096)
        for e in r['entries']:
            if e['seq'] in seen_seq:
                continue
            seen_seq.add(e['seq'])
            if e['kind'] != 4:
                continue
            a = e['addr']
            if DMA_LO <= a < DMA_HI:
                dma_events.append(e)
            elif VM_LO <= a < VM_HI:
                vram_writes.append(e)

    pull()  # baseline drain
    dma_events.clear(); vram_writes.clear()

    # walk DOWN out of town in 8-frame steps, pulling the ring each step
    v = 0x3FF & ~0x080
    arrived = False
    for step in range(60):
        c.call(cmd='set_keyinput', value=v)
        c.call(cmd='run_frames', n=8, value=v)
        pull()
        mid = map_id(c)
        if step % 6 == 0 or mid == 0:
            print(f'step {step}: MAP_ID={mid} pos={pos(c)}', flush=True)
        if mid == 0:
            arrived = True
            break
    c.call(cmd='set_keyinput', value=0x3FF)
    print('arrived overworld:', arrived, 'pos:', pos(c), flush=True)

    blk = vram(c, 0x0800, 0x800)
    print(f'VRAM 0x0800 on arrival vs battle map: {diffn(blk, BATTLE_MAP)}/2048 bytes differ', flush=True)
    open(f'{OUT}/vram0800_on_arrival.bin', 'wb').write(blk)

    # idle 120 frames (no walking), dump again
    c.run(120)
    pull()
    blk2 = vram(c, 0x0800, 0x800)
    print(f'VRAM 0x0800 after 120 idle frames vs battle map: {diffn(blk2, BATTLE_MAP)}/2048; vs arrival: {diffn(blk2, blk)}/2048', flush=True)

    print(f'\nDMA3-reg write events accumulated: {len(dma_events)}')
    # group consecutive (SAD,DAD,CNT) triples by the CNT-write PC
    i = 0
    while i < len(dma_events):
        e = dma_events[i]
        if e['addr'] == 0x040000DC:  # CNT written last in the usual order
            sad = next((x['value'] for x in reversed(dma_events[:i]) if x['addr'] == 0x040000D4), None)
            dad = next((x['value'] for x in reversed(dma_events[:i]) if x['addr'] == 0x040000D8), None)
            print(f"  CNT pc=0x{e['pc']:08X} cnt=0x{e['value']:08X} sad=0x{sad:08X} dad=0x{dad:08X}" if sad is not None else
                  f"  CNT pc=0x{e['pc']:08X} cnt=0x{e['value']:08X} (no SAD/DAD seen)")
        i += 1
    print(f'\ndirect CPU writes into VRAM 0x0800..0x1000: {len(vram_writes)}')
    from collections import Counter
    for pc, n in Counter(e['pc'] for e in vram_writes).most_common(10):
        print(f'  pc=0x{pc:08X} x{n}')
    json.dump({'dma': dma_events, 'vram': vram_writes}, open(f'{OUT}/transition_trace.json', 'w'))


if __name__ == '__main__':
    main()
