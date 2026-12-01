#!/usr/bin/env python3
"""Trace #5, experiment 8: byte-exact stream->VRAM validation at the flip.

Paces RIGHT/LEFT from the field-spot state until BG2 == the known
battle map, then immediately dumps the stream buffer (EWRAM
0x02005810, 0x1200 bytes) and VRAM 0x0800 and compares the BG2
command payload at 0x020058D6 against the live VRAM map.
"""
import sys
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
from tcp_drive import Client

STATES = '/home/hatch/workspace/bof-drive-assessment/tools/states'
EP = '/home/hatch/workspace/bof-drive-assessment/tools/trace3/entryproof/vram.bin'
OUT = '/home/hatch/workspace/bof-drive-assessment/tools/trace5'


def read(c, cmd, addr, n):
    out = b''
    while len(out) < n:
        out += bytes.fromhex(c.call(cmd=cmd, addr=addr + len(out),
                                    len=min(0x2000, n - len(out)))['data'])
    return out


def diffb(a, b):
    return sum(1 for x, y in zip(a, b) if x != y)


def main():
    target = open(EP, 'rb').read()[0x800:0x1000]
    c = Client(8943)
    print(c.call(cmd='ping'), flush=True)
    c.call(cmd='savestate_load', path=f'{STATES}/bof1r_field_spot.state')
    c.run(30)
    for step in range(200):
        bit = 0x010 if step % 2 == 0 else 0x020
        v = 0x3FF & ~bit
        left = 40
        flipped = False
        while left > 0:
            s = min(5, left)
            c.call(cmd='set_keyinput', value=v)
            c.call(cmd='run_frames', n=s, value=v)
            left -= s
            if diffb(read(c, 'read_vram', 0x800, 0x800), target) == 0:
                flipped = True
                break
        if flipped:
            print(f'flipped at step {step}', flush=True)
            break
    else:
        print('no battle', flush=True)
        return
    vram = read(c, 'read_vram', 0x800, 0x800)
    stream = read(c, 'read_ewram', 0x02005810, 0x1200)
    open(f'{OUT}/stream_at_flip.bin', 'wb').write(stream)
    payload = stream[0xC6:0xC6 + 2048]
    print('stream BG2 payload @0x020058D6 vs live VRAM map:',
          diffb(payload, vram), '/2048 bytes differ')
    print('vs entryproof VRAM map:', diffb(payload, target), '/2048')
    print('stream head:', stream[:32].hex())
    print('bytes before payload (0x58C6..0x58D6):', stream[0xB6:0xC6].hex())


if __name__ == '__main__':
    main()
