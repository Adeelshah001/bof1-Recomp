#!/usr/bin/env python3
"""Trace #6 validation: simulate caller A's two builder calls for the
starting scene (descriptor 6) from captured EWRAM + ROM, convert, and
diff the produced stream against cap/stream.bin (at-flip capture)."""
import sys, struct
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace6')
from sim import World, Rec

CAP = '/home/hatch/workspace/bof-drive-assessment/tools/trace6/cap'

def load_rec(path, base_off=0):
    b = open(path, 'rb').read()
    r = Rec()
    for off in range(0, 0x60, 2):
        r.s(off, struct.unpack_from('<H', b, off)[0])
    r.ptrA, r.ptrB, r.ptrC, r.ptrD = struct.unpack_from('<IIII', b, 0x1C)
    return r

def main():
    ew = bytearray(open(f'{CAP}/ewram_full.bin', 'rb').read())
    w = World(ewram=ew)
    w.cursor = 0  # orchestrator sets [0x03004194] = 0 before caller A
    w.zone_grid = bytes(ew[0x0202B1C0 - 0x02000000:0x0202B1C0 - 0x02000000 + 0x1000])
    w.flag40EC = 1
    w.subrec0 = 0
    w.map_id = 0
    w.flag2508 = 0
    w.seedA4 = 35
    w.addend418C = 0

    main_rec = load_rec(f'{CAP}/scene_rec.bin')
    # caller A / 0x08028980 entry state: x/y from camera, control fields reset
    main_rec.s(0x02, 0x0F00); main_rec.s(0x06, 0x2F00)
    main_rec.s(0x38, 0)
    rec50 = load_rec(f'{CAP}/rec_50.bin')
    rec50.s(0x02, 0); rec50.s(0x06, 0); rec50.s(0x38, 0x1000)

    w.builder(main_rec)
    cur_after_main = w.cursor
    # caller A cursor rewind (scene +0x96 == 1 for this scene)
    w.cursor = (w.cursor - 1) & 0xFFFF  # rewind; rec50 entry-skip cancels it
    w.builder(rec50)
    end_units = w.cursor
    w.converter()

    ref = open(f'{CAP}/stream.bin', 'rb').read()
    mine = bytes(w.stream[:end_units * 2])
    refb = ref[:end_units * 2]
    d = sum(1 for a, b in zip(mine, refb) if a != b)
    print(f'pending commands: sim {w.pending} (capture parse: 136)')
    print(f'stream length: sim {len(mine)} bytes (consumed capture: 0x11D2)')
    print(f'byte diff over sim length: {d}/{len(mine)}')
    print(f'idx range used: {w.idx_range}')
    print(f'cells appended: {w.cell_counter}')
    # command-by-command comparison
    def parse(buf):
        cmds = []
        pos = 2
        while pos + 6 <= len(buf):
            mode, size, dest = struct.unpack_from('<HHH', buf, pos)
            cmds.append((mode, size, dest, buf[pos + 6:pos + 6 + size]))
            pos += 6 + size
        return cmds
    cm, cr = parse(mine), parse(refb)
    print(f'commands: sim {len(cm)} vs capture {len(cr)}')
    bad = 0
    for i, (a, b) in enumerate(zip(cm, cr)):
        if a != b:
            bad += 1
            if bad <= 5:
                print(f'  cmd{i}: sim mode={a[0]:#x} size={a[1]:#x} dest={a[2]:#06x} | cap mode={b[0]:#x} size={b[1]:#x} dest={b[2]:#06x}')
                pa, pb = a[3], b[3]
                dd = [j for j in range(min(len(pa), len(pb))) if pa[j] != pb[j]]
                print(f'    payload diff bytes: {len(dd)} first at {dd[:4]}')
    print(f'command mismatches: {bad}/{len(cm)}')

if __name__ == '__main__':
    main()
