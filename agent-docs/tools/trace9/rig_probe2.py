#!/usr/bin/env python3
"""Trace #9 rig probe 2: re-roll battles from the field spot state with
varied idle frames; classify each as BRIGHT or DARK by palette bank 3;
save field-before and battle-settled IWRAM/EWRAM for selector diffing."""
import sys, struct, os
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace7')
from tcp_drive import Client
import pairing as P
from map_battle import trigger_battle, in_battle

ST = '/home/hatch/workspace/bof-drive-assessment/tools/states'
OUT = '/home/hatch/workspace/bof-drive-assessment/tools/trace9/rolls'
os.makedirs(OUT, exist_ok=True)
c = Client(8943)
print(c.call(cmd='ping'), flush=True)

def read_all(cmd, total):
    out = b''
    while len(out) < total:
        r = c.call(cmd=cmd, addr=len(out), len=min(0x2000, total - len(out)))
        out += bytes.fromhex(r['data'])
    return out

def bank(pal, k): return pal[k * 32:(k + 1) * 32]
def tint_bank(b):
    out = []
    for i in range(16):
        v = struct.unpack_from('<H', b, i * 2)[0]
        r, g, bl = v & 31, (v >> 5) & 31, (v >> 10) & 31
        out.append(r | (max(0, g - 5) << 5) | (max(0, bl - 6) << 10))
    return struct.pack('<16H', *out)

bright_shadow = P.palette_shadow([P.pal_B(0), P.pal_A(4)])
BRIGHT3 = bank(bright_shadow, 3)
DARK3 = tint_bank(BRIGHT3)

counts = {'BRIGHT': 0, 'DARK': 0}
attempt = 0
while attempt < 16 and (counts['DARK'] < 2 or counts['BRIGHT'] < 3):
    attempt += 1
    c.call(cmd='savestate_load', path=f'{ST}/bof1r_field_spot.state')
    c.run(30)
    idle = attempt * 137  # vary the roll
    c.call(cmd='set_keyinput', value=0x3FF)
    c.run(idle)
    field_iw = read_all('read_iwram', 0x8000)
    ok = trigger_battle(c)
    if not ok:
        print(f'attempt {attempt}: no battle triggered', flush=True)
        continue
    c.run(500)
    pal = read_all('read_pal', 0x400)
    b3 = bank(pal, 3)
    cls = 'BRIGHT' if b3 == BRIGHT3 else ('DARK' if b3 == DARK3 else 'OTHER')
    print(f'attempt {attempt} (idle {idle}): {cls}', flush=True)
    if cls == 'OTHER':
        print('  bank3:', b3.hex(), flush=True)
        continue
    counts[cls] += 1
    tag = f'{cls.lower()}{counts[cls]}'
    open(f'{OUT}/{tag}_field_iwram.bin', 'wb').write(field_iw)
    open(f'{OUT}/{tag}_battle_iwram.bin', 'wb').write(read_all('read_iwram', 0x8000))
    open(f'{OUT}/{tag}_battle_ewram.bin', 'wb').write(read_all('read_ewram', 0x40000))
    open(f'{OUT}/{tag}_battle_pal.bin', 'wb').write(pal)
print('done:', counts, flush=True)
