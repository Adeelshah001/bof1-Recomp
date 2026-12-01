#!/usr/bin/env python3
"""Trace #10: validate the fixed assembly against all 65 mass captures.

Fixed stack (mid=0 captures): BOOT -> B(mid) -> fixed DMA records
{10,11,12,13,15,16,17,114} -> EXTRA blocks (4, no ADC0/BC00 fragments)
-> COMMON BLOCK (0x8180E3C -> 0xA9E0, 0x1620 B) -> A(byte) REVERSED
-> chain(T) records -> MAP-0 chunk.
chain(T) = records whose full data is found in the capture span
0x4000..0xC000 (dest-sorted), plus a repair loop: any still-wrong
referenced tile's capture bytes are located in ROM, the containing
record is added at its implied dest. Success per T: every referenced
tile of uniform_zone_ground(6, T) byte-exact vs the capture.
Writes chains_final.json {T: [[dest, rom_src, size], ...]}.
"""
import sys, json
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace7')
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace8')
import pairing as P
from enumerate3 import grounds, DMA, EXTRA, BOOT, rec_data, ZONE_OF_BYTE
from decode_map import uniform_zone_ground

ROM = P.ROM; B = 0x08000000
BASE = '/home/hatch/workspace/bof-drive-assessment'
REC_TAB, DATA = 0x0819D980, 0x0815327C
BLOCK = (0xA9E0, 0x8180E3C, 0x1620)
FIXED_DMA = [i for i in DMA if i not in (37, 38, 39, 164)]
EXTRA_FIXED = [e for e in EXTRA if e[0] not in (0xADC0, 0xBC00)]

def record(idx):
    o = REC_TAB - B + idx * 6
    so = ROM[o] | (ROM[o+1] << 8) | (ROM[o+2] << 16)
    return DATA + so, int.from_bytes(ROM[o+4:o+6], 'little')

RECORDS = []
for idx in range(1024):
    src, size = record(idx)
    if size < 64 or size > 0x4000 or src + size > B + len(ROM): continue
    data = ROM[src - B: src - B + size]
    if len(set(data)) < 8: continue
    RECORDS.append((idx, src, size, data))

def base_model(b):
    m = bytearray(0x10000)
    def put(addr, src, size):
        m[addr:addr + size] = (open(f'{BASE}/tools/trace7/pristine/battle_vram.bin', 'rb').read()[addr:addr + size]
                               if src is None else ROM[src - B: src - B + size])
    for a, s, n in BOOT: put(a, s, n)
    for c in P.tiles_B(0): put(0x4000 + c['dest'], c['rom_src'], c['size'])
    for i in FIXED_DMA:
        src, size = rec_data(i); put(DMA[i], src, size)
    for a, s, n in EXTRA_FIXED: put(a, s, n)
    put(*BLOCK)
    for c in reversed(P.tiles_A(b)):
        put(0x4000 + c['dest'], c['rom_src'], c['size'])
    put(0x4400, 0x0816F4BC, 1472)
    return m

def bad_tiles(model, V, T):
    return [t for t in grounds[T]['tiles']
            if model[0x4000 + t * 32: 0x4000 + t * 32 + 32] != V[0x4000 + t * 32: 0x4000 + t * 32 + 32]]

log = json.load(open(f'{BASE}/tools/trace10/caps/capture_log.json'))
chains_final, report = {}, {}
for Ts, info in sorted(log.items(), key=lambda kv: int(kv[0])):
    T, b = int(Ts), info['byte']
    if info['status'] != 'ok': continue
    V = open(f'{BASE}/tools/trace10/caps/vram_b{b:03d}.bin', 'rb').read()
    span = bytes(V[0x4000:0xC000])
    matched = []
    for idx, src, size, data in RECORDS:
        start = 0
        while True:
            k = span.find(data, start)
            if k < 0: break
            matched.append((0x4000 + k, src, size)); start = k + 1
    model = base_model(b)
    chain = []
    for dest, src, size in sorted(set(matched)):
        # skip matches fully below the block: base stack territory,
        # unless they differ from what base already has there
        if model[dest:dest + size] == ROM[src - B: src - B + size]: continue
        model[dest:dest + size] = ROM[src - B: src - B + size]
        chain.append([dest, src, size])
    # repair loop for partially overwritten records
    unres = []
    for _ in range(12):
        bad = bad_tiles(model, V, T)
        if not bad: break
        t = bad[0]
        cb = bytes(V[0x4000 + t * 32: 0x4000 + t * 32 + 32])
        k = ROM.find(cb)
        fixed = False
        if k >= 0:
            s = B + k
            for idx, src, size, data in RECORDS:
                if src <= s < src + size:
                    dest = (0x4000 + t * 32) - (s - src)
                    if dest >= 0x4000 and (dest - 0x4000) % 0x200 == 0:
                        model[dest:dest + size] = ROM[src - B: src - B + size]
                        chain.append([dest, src, size]); fixed = True
                    break
        if not fixed:
            unres = bad; break
    bad = bad_tiles(model, V, T)
    chains_final[Ts] = chain
    report[Ts] = {'byte': b, 'chain': chain, 'bad': bad}
    print(f'T={T:>2} b={b:>3}: chain {[(hex(d), hex(s), n) for d, s, n in chain]} bad={bad}')
json.dump(chains_final, open(f'{BASE}/tools/trace10/chains_final.json', 'w'), indent=1)
json.dump(report, open(f'{BASE}/tools/trace10/validate_report.json', 'w'), indent=1)
ok = sum(1 for r in report.values() if not r['bad'])
print(f'{ok}/{len(report)} zone types fully explained')
