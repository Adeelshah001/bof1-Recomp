#!/usr/bin/env python3
"""Trace #10: extract the per-zone record chain from the mass
captures. For each captured (T, byte): expected region content =
common block (ROM 0x8180E3C -> VRAM 0xA9E0, 0x1620 B) with the
byte's caller-A chain applied on top; chain(T) = the maximal
VRAM intervals in 0xA9E0..0xC000 where the capture differs from
expected, each resolved to its ROM source run.
Also validates decode_map: capture BG2 map vs
uniform_zone_ground(6, T). Writes chains.json + report."""
import sys, os, json
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace7')
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace8')
import pairing as P
from decode_map import uniform_zone_ground

BASE = '/home/hatch/workspace/bof-drive-assessment'
CAPS = f'{BASE}/tools/trace10/caps'
ROM = P.ROM
BLOCK_ADDR, BLOCK_SRC, BLOCK_SIZE = 0xA9E0, 0x8180E3C, 0x1620
LO, HI = 0xA9E0, 0xC000

log = json.load(open(f'{CAPS}/capture_log.json'))
chains, report = {}, {}
for Ts, info in sorted(log.items(), key=lambda kv: int(kv[0])):
    T, b = int(Ts), info['byte']
    if info['status'] != 'ok':
        report[Ts] = dict(byte=b, status=info['status'])
        continue
    V = open(f'{CAPS}/vram_b{b:03d}.bin', 'rb').read()
    # ground validation
    g, _ = uniform_zone_ground(6, T)
    gdiff = sum(1 for i in range(2048) if g[i] != V[0x800 + i])
    # expected region
    exp = bytearray(0x10000)
    exp[BLOCK_ADDR:BLOCK_ADDR + BLOCK_SIZE] = ROM[BLOCK_SRC - 0x08000000: BLOCK_SRC - 0x08000000 + BLOCK_SIZE]
    for c in P.tiles_A(b):
        a = 0x4000 + c['dest']
        exp[a:a + c['size']] = ROM[c['rom_src'] - 0x08000000: c['rom_src'] - 0x08000000 + c['size']]
    # residual intervals
    loads, bad = [], []
    i = LO
    while i < HI:
        if V[i] != exp[i]:
            j = i
            while j < HI and V[j] != exp[j]: j += 1
            seg = V[i:j]
            at = ROM.find(seg[:64]) if len(seg) >= 64 else ROM.find(seg)
            if at >= 0 and ROM[at:at + len(seg)] == seg:
                loads.append([i, at + 0x08000000, len(seg)])
            else:
                bad.append([i, j - i])
            i = j
        else:
            i += 1
    chains[Ts] = loads
    report[Ts] = dict(byte=b, ground_diff_bytes=gdiff, loads=loads,
                      unresolved=bad)
    print(f'T={T} byte={b}: ground diff {gdiff}/2048 B, chain loads '
          f'{[(hex(a), hex(s), n) for a, s, n in loads]}, unresolved {bad}',
          flush=True)
json.dump(chains, open(f'{BASE}/tools/trace10/chains.json', 'w'), indent=1)
json.dump(report, open(f'{BASE}/tools/trace10/chains_report.json', 'w'), indent=1)
print('chains.json written:', len(chains), 'zone types')
