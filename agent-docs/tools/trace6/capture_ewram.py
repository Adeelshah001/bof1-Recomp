#!/usr/bin/env python3
"""Trace #6: full EWRAM + key globals at the battle flip (same flow as capture_flip)."""
import sys, struct
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
from tcp_drive import Client

STATES = '/home/hatch/workspace/bof-drive-assessment/tools/states'
EP = '/home/hatch/workspace/bof-drive-assessment/tools/trace3/entryproof/vram.bin'
OUT = '/home/hatch/workspace/bof-drive-assessment/tools/trace6/cap'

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
    ew = read(c, 'read_ewram', 0x02000000, 0x40000)
    open(f'{OUT}/ewram_full.bin', 'wb').write(ew)
    print('ewram dumped', len(ew), flush=True)
    iw = read(c, 'read_iwram', 0x03002000, 0x1000)
    open(f'{OUT}/iwram_2000.bin', 'wb').write(iw)
    print('iwram dumped', flush=True)
    def u16(b, o): return struct.unpack_from('<H', b, o)[0]
    print('[0x030023D4] =', hex(u16(iw, 0x3D4)), ' [0x03002508] =', hex(u16(iw, 0x508)),
          ' [0x03002AB0] x,y =', hex(u16(iw, 0xAB0)), hex(u16(iw, 0xAB4)), '/', hex(u16(iw, 0xAB2)), hex(u16(iw, 0xAB6)), flush=True)

if __name__ == '__main__':
    main()
