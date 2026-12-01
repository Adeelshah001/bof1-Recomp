#!/usr/bin/env python3
"""Trace #10: one override battle per reachable zone type at MAP_ID 0.
For each reachable T, pick the smallest reachable byte with
ZONE_OF_BYTE[b] == T, force arg (b<<8)|1 via [0x03004EE8], dump VRAM.
Output: tools/trace10/caps/vram_b<NNN>.bin + progress log on stdout."""
import sys, os, json, struct
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace7')
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace8')
from tcp_drive import Client
from map_battle import trigger_battle, in_battle, read_all
import pairing as P

ST = '/home/hatch/workspace/bof-drive-assessment/tools/states'
OUT = '/home/hatch/workspace/bof-drive-assessment/tools/trace10/caps'
os.makedirs(OUT, exist_ok=True)
ROMB = P.ROM
ZONE_OF_BYTE = {b: ROMB[0x08150B3F - 0x08000000 + b] for b in range(256)}
E = json.load(open('/home/hatch/workspace/bof-drive-assessment/tools/trace8/enumerate.json'))
reach = set(E['pathA_bytes']) | set(E['scripted_bytes']) | set(E['dynamic_bytes'])
for v in E['pathB_branch'].values(): reach |= set(v)
for m in range(496):
    reach.add(ROMB[0x0815173C - 0x08000000 + 2 * m])
    reach.add(ROMB[0x0815173C - 0x08000000 + 2 * m + 1])
by_T = {}
for b in sorted(reach):
    by_T.setdefault(ZONE_OF_BYTE[b], b)
print(f'reachable zone types: {len(by_T)}', flush=True)

c = Client(8943)
print(c.call(cmd='ping'), flush=True)
results = {}
for T, b in sorted(by_T.items()):
    fn = f'{OUT}/vram_b{b:03d}.bin'
    if os.path.exists(fn):
        results[T] = dict(byte=b, status='cached')
        continue
    try:
        c.call(cmd='savestate_load', path=f'{ST}/bof1r_field_spot.state')
        c.run(30)
        assert struct.unpack('<H', c.iwram(0x2484, 2))[0] == 0
        c.call(cmd='write_mem', addr=0x03004EE8,
               hex=struct.pack('<I', (b << 8) | 1).hex())
        ok = trigger_battle(c)
        if not ok:
            results[T] = dict(byte=b, status='NO BATTLE')
            print(f'T={T} byte={b}: NO BATTLE', flush=True)
            continue
        c.run(500)
        ab = c.iwram(0x23E0 + 0xAB, 1)[0]
        vram = read_all(c, 'read_vram', 0x10000)
        open(fn, 'wb').write(vram)
        results[T] = dict(byte=b, status='ok', record_AB=ab,
                          dispcnt=hex(c.io()['dispcnt']))
        print(f'T={T} byte={b}: ok (record+0xAB={ab})', flush=True)
    except Exception as ex:
        results[T] = dict(byte=b, status=f'ERROR {ex}')
        print(f'T={T} byte={b}: ERROR {ex}', flush=True)
json.dump(results, open(f'{OUT}/capture_log.json', 'w'), indent=1)
print('done', flush=True)
