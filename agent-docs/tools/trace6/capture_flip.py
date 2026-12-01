#!/usr/bin/env python3
"""Trace #6: capture full builder state at the battle flip (descriptor 6 scene).

Loads the field-spot state, paces to trigger a battle, and the moment
VRAM 0x0800 equals the known battle map, dumps: the upload stream,
both builder records, the four EWRAM byte planes, the zone grid,
key IWRAM globals, and the scene record.
"""
import sys, json, struct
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
    mid = read(c, 'read_iwram', 0x03002484, 2)
    print('MAP_ID after load:', mid[0] | (mid[1] << 8), flush=True)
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
    dumps = {
        'stream.bin':      ('read_ewram', 0x02005810, 0x1400),
        'plane_02000810.bin': ('read_ewram', 0x02000810, 0x2000),
        'plane_0200D280.bin': ('read_ewram', 0x0200D280, 0x2000),
        'plane_020131B0.bin': ('read_ewram', 0x020131B0, 0x2000),
        'plane_020171B0.bin': ('read_ewram', 0x020171B0, 0x2000),
        'zone_grid.bin':   ('read_ewram', 0x0202B1C0, 0x1000),
        'scene_rec.bin':   ('read_iwram', 0x030023E0, 0x100),
        'iwram_globals.bin': ('read_iwram', 0x03004000, 0x1000),
        'vram0800.bin':    ('read_vram', 0x800, 0x800),
    }
    for name, (cmd, addr, n) in dumps.items():
        open(f'{OUT}/{name}', 'wb').write(read(c, cmd, addr, n))
        print('dumped', name, flush=True)
    # main record pointer at [0x03004880]
    mp = read(c, 'read_iwram', 0x03004880, 4)
    main_ptr = struct.unpack('<I', mp)[0]
    print('main record ptr:', hex(main_ptr), flush=True)
    if 0x02000000 <= main_ptr < 0x02040000:
        open(f'{OUT}/rec_main.bin', 'wb').write(read(c, 'read_ewram', main_ptr, 0x80))
    elif 0x03000000 <= main_ptr < 0x03008000:
        open(f'{OUT}/rec_main.bin', 'wb').write(read(c, 'read_iwram', main_ptr, 0x80))
    open(f'{OUT}/rec_50.bin', 'wb').write(read(c, 'read_iwram', 0x03002430, 0x80))
    open(f'{OUT}/rec_a0.bin', 'wb').write(read(c, 'read_iwram', 0x03002480, 0x60))
    meta = {'main_ptr': main_ptr}
    json.dump(meta, open(f'{OUT}/meta.json', 'w'))
    print('done', flush=True)

if __name__ == '__main__':
    main()
