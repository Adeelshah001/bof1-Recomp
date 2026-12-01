#!/usr/bin/env python3
"""Trace #9 rig probe 1: the field spot's palette state, and whether the
shadow-B offset changes as field time passes (time-of-day hypothesis)."""
import sys, struct
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
from tcp_drive import Client

ST = '/home/hatch/workspace/bof-drive-assessment/tools/states'
c = Client(8943)
print(c.call(cmd='ping'), flush=True)
c.call(cmd='savestate_load', path=f'{ST}/bof1r_field_spot.state')
c.run(30)

def dump(cmd, addr, n):
    out = b''
    while len(out) < n:
        out += bytes.fromhex(c.call(cmd=cmd, addr=addr + len(out),
                                    len=min(0x2000, n - len(out)))['data'])
    return out

def bank(pal, k): return list(struct.unpack('<16H', pal[k * 32:(k + 1) * 32]))
def rgb(v): return (v & 31, (v >> 5) & 31, (v >> 10) & 31)

def offset_of(A, B, k):
    ba, bb = bank(A, k), bank(B, k)
    if ba == bb: return 'equal'
    for i in range(16):
        ra, ga, bl = rgb(ba[i]); rb, gb, bb2 = rgb(bb[i])
        if 8 <= ra <= 22 and 8 <= ga <= 22 and 8 <= bl <= 22:
            off = (rb - ra, gb - ga, bb2 - bl)
            ok = all(rgb(bb[j]) == tuple(min(31, max(0, x + o)) for x, o in zip(rgb(ba[j]), off))
                     for j in range(16))
            if ok: return f'offset {off}'
    return 'no single offset'

def measure(tag):
    iw = dump('read_iwram', 0x03000000, 0x8000)
    mid = struct.unpack_from('<H', iw, 0x2484)[0]
    pos = struct.unpack_from('<II', iw, 0x2AB0)
    ew = dump('read_ewram', 0x02020FC0, 0x400)
    A, B = ew[:512], ew[0x200:0x400]
    pal = dump('read_pal', 0, 512)
    offs = [offset_of(A, B, k) for k in (3, 4, 5)]
    pal_eq = {k: ('A' if bank(pal, k) == bank(A, k) else ('B' if bank(pal, k) == bank(B, k) else '?'))
              for k in (3, 4, 5)}
    print(f'{tag}: MAP_ID={mid} pos={pos} zone=0x{iw[0x45B1]:02x} variant=0x{iw[0x45B2]:02x} '
          f'sceneA0=0x{iw[0x2480]:02x} script=0x{iw[0x248B]:02x} B-vs-A banks3-5={offs} palRAM=={pal_eq}',
          flush=True)
    return iw, ew, pal

measure('field spot at load')
# prime input ownership, then idle in the field in chunks; re-measure
c.call(cmd='set_keyinput', value=0x3FF)
for i in range(6):
    c.run(600)
    measure(f'field idle +{(i + 1) * 600}f')
