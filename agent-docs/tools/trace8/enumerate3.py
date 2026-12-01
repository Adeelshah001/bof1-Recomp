#!/usr/bin/env python3
"""Trace #8, final pass: pixel-level battle LOOKS with the complete
measured tile-load stack:
  boot block (VRAM tiles 0-15, identical in field+battle captures)
  -> caller-B chain (per MAP_ID) -> caller-A chain (per byte)
  -> battle DMA record set {10,11,12,13,15,16,17,37,38,39,114,164}
  -> battle common blocks (0x081B2DE4->0x6000, 0x081B3A8C->0x8000,
     0x081D89A4->0x9600, 0x081B53AC->0x9920, 0x0818121C->0xADC0,
     0x0818205C->0xBC00)
The DMA set + common blocks are byte-identical in 5 independent
battle captures (traces #7/#8). MAP_ID 0 also inherits the field
chunk ROM 0x0816F4BC at VRAM 0x4400 (present in its field capture).
A look = (zone type T, referenced tile bytes, referenced palette
banks) of the descriptor-6 uniform-zone ground.
"""
import sys, json, hashlib
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace7')
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
import pairing as P
from decode_map import uniform_zone_ground

def sha(b): return hashlib.sha1(b).hexdigest()[:12]
ROMB = open('/home/hatch/workspace/bof-drive-assessment/roms/bof1_improved_usa.gba', 'rb').read()
def u8(a): return ROMB[a - 0x08000000]
DATA, RECORDS = 0x0815327C, 0x0819D980
BV = open('/home/hatch/workspace/bof-drive-assessment/tools/trace7/pristine/battle_vram.bin', 'rb').read()
DMA = {10: 0x4A00, 11: 0x5000, 12: 0x6000, 13: 0x6E00, 15: 0x7E00,
       16: 0x5C00, 17: 0x7600, 37: 0xAA00, 38: 0xB800, 39: 0xB400,
       114: 0x7C00, 164: 0xBE00}
EXTRA = [(0x6000, 0x081B2DE4, 512), (0x8000, 0x081B3A8C, 5632),
         (0x9600, 0x081D89A4, 800), (0x9920, 0x081B53AC, 1760),
         (0xADC0, 0x0818121C, 1600), (0xBC00, 0x0818205C, 1024)]
BOOT = [(0x4000, None, 512)]  # data taken from the pristine capture

def rec_data(i):
    r = RECORDS + i * 6
    src = P.u8(r) | (P.u8(r + 1) << 8) | (P.u8(r + 2) << 16)
    return DATA + src, P.u16(r + 4)

def layers_for(mid, b, use_B=True):
    L = [(a, s, n) for a, s, n in BOOT]
    if use_B:
        L += [(0x4000 + c['dest'], c['rom_src'], c['size']) for c in P.tiles_B(mid)]
    L += [(0x4000 + c['dest'], c['rom_src'], c['size']) for c in P.tiles_A(b)]
    for i, dest in DMA.items():
        src, size = rec_data(i)
        L.append((dest, src, size))
    L += EXTRA
    if mid == 0:
        L.append((0x4400, 0x0816F4BC, 1472))  # MAP 0 field-inherited chunk
    return L

def layer_bytes(addr, src, size):
    if src is None: return BV[addr:addr + size]
    return P.rom(src, size)

ZONE_OF_BYTE = {b: u8(0x08150B3F + b) for b in range(256)}
E = json.load(open('/home/hatch/workspace/bof-drive-assessment/tools/trace8/enumerate.json'))
_reach = set(E['pathA_bytes']) | set(E['scripted_bytes']) | set(E['dynamic_bytes'])
for _v in E['pathB_branch'].values(): _reach |= set(_v)
for _m in range(496):
    _reach.add(ROMB[0x0815173C - 0x08000000 + 2 * _m])
    _reach.add(ROMB[0x0815173C - 0x08000000 + 2 * _m + 1])
REACH_T = sorted(set(ZONE_OF_BYTE[b] for b in _reach))
grounds = {}
for T in REACH_T:
    g, _ = uniform_zone_ground(6, T)
    tiles, banks = set(), set()
    for i in range(0, 2048, 2):
        cell = g[i] | (g[i + 1] << 8)
        tiles.add(cell & 0x3FF); banks.add((cell >> 12) & 0xF)
    grounds[T] = dict(ground=g, tiles=tiles, banks=banks)
print(f'grounds built: {len(grounds)}', flush=True)

def look_key(mid, b, use_B=True):
    T = ZONE_OF_BYTE[b]
    ref = grounds[T]['tiles']
    got = {}
    for addr, src, size in layers_for(mid, b, use_B):
        lo = (addr - 0x4000) // 32
        data = layer_bytes(addr, src, size)
        for t in range(lo, lo + size // 32):
            if t in ref: got[t] = data[(t - lo) * 32:(t - lo) * 32 + 32]
    missing = sorted(ref - set(got))
    th = sha(b''.join(got[t] for t in sorted(ref & set(got))))
    sh = P.palette_shadow([P.pal_B(mid) if use_B else [], P.pal_A(b)])
    pal = b''.join(sh[k * 32:(k + 1) * 32] for k in sorted(grounds[T]['banks']))
    return (T, th, sha(pal)), missing

def main():
    pathA = E['pathA_bytes']
    branch = {int(k): v for k, v in E['pathB_branch'].items()}
    looks = {}
    def add(mid, b, src):
        key, missing = look_key(mid, b)
        L = looks.setdefault(key, dict(T=key[0], tilehash=key[1], palhash=key[2],
                                       rep=(mid, b), pairs=[], uncovered=missing))
        L['pairs'].append((mid, b, src))
    for mid in range(496):
        if E['maps'][str(mid)]['gate'] == 0: continue
        for b in pathA: add(mid, b, 'pathA')
        t3 = sorted(set([ROMB[0x0815173C - 0x08000000 + 2 * mid],
                         ROMB[0x0815173C - 0x08000000 + 2 * mid + 1]]))
        for b in branch.get(mid, t3): add(mid, b, 'pathB')
    print(f'DISTINCT PIXEL-LEVEL RANDOM-ENCOUNTER LOOKS: {len(looks)}')
    bad = [L for L in looks.values() if L['uncovered']]
    print(f'  with uncovered referenced tiles: {len(bad)}')
    for L in bad[:10]:
        print(f"    T={L['T']} rep={L['rep']} uncovered={L['uncovered']}")
    tier2 = {}
    for t in E['tier2']:
        b = t['byte']
        key, missing = look_key(0, b, use_B=False)
        tier2[b] = dict(T=key[0], tilehash=key[1], palhash=key[2],
                        uncovered=missing, palB_independent=t['palB_independent'])
    out = dict(n_looks=len(looks),
               looks=[dict(T=L['T'], tilehash=L['tilehash'], palhash=L['palhash'],
                           mid=L['rep'][0], byte=L['rep'][1], n_pairs=len(L['pairs']),
                           pairs=L['pairs'][:6], uncovered=L['uncovered'])
                      for L in looks.values()],
               tier2={str(k): v for k, v in tier2.items()})
    with open('/home/hatch/workspace/bof-drive-assessment/tools/trace8/looks.json', 'w') as f:
        json.dump(out, f, indent=1)
    print(f'tier2 bytes: {len(tier2)}')

if __name__ == '__main__':
    main()
