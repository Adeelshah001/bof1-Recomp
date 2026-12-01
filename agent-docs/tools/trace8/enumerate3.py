#!/usr/bin/env python3
"""Trace #8, final pass: pixel-level battle LOOKS with the complete
measured tile-load stack. FIXED by trace #10 (2026-12-01): the trace-#8
stack was wrong in VRAM 0xA9E0..0xC000 for every zone type except 9 --
it filled the region with byte 4's records {37,38,39,164} + two
fragments of the common block, so mixed-zone scenes drew non-dominant
zones with byte 4's graphics (the corner scramble). True stack
(proven byte-exact on 65 live override captures, one per reachable
zone type; every referenced tile of every zone ground matches):
  boot block -> caller-B chain (per MAP_ID) -> fixed DMA records
  {10,11,12,13,15,16,17,114} -> common blocks (0x081B2DE4->0x6000,
  0x081B3A8C->0x8000, 0x081D89A4->0x9600, 0x081B53AC->0x9920)
  -> COMMON BLOCK 0x8180E3C -> VRAM 0xA9E0 (0x1620 B, every battle)
  -> caller-A chain (per byte, REVERSED stream order: later stream
     entries load first, earlier entries land on top)
  -> per-zone-type record chain CHAINS[T], T = ZONE_OF_BYTE[byte]
     (268 loads over 65 zone types, extracted from the captures)
MAP_ID 0 also inherits the field chunk ROM 0x0816F4BC at VRAM 0x4400.
A look = (zone type T, referenced tile bytes, referenced palette
banks) of the descriptor-6 uniform-zone ground.
Trace #8, final pass: pixel-level battle LOOKS with the complete
measured tile-load stack. FIXED by trace #10 (2026-12-01): the trace-#8
stack was wrong in VRAM 0xA9E0..0xC000 for every zone type except 9 --
it filled the region with byte 4's records {37,38,39,164} + two
fragments of the common block, so mixed-zone scenes drew non-dominant
zones with byte 4's graphics (the corner scramble). True stack
(proven byte-exact on 65 live override captures, one per reachable
zone type; every referenced tile of every zone ground matches):
  boot block -> caller-B chain (per MAP_ID) -> fixed DMA records
  {10,11,12,13,15,16,17,114} -> common blocks (0x081B2DE4->0x6000,
  0x081B3A8C->0x8000, 0x081D89A4->0x9600, 0x081B53AC->0x9920)
  -> COMMON BLOCK 0x8180E3C -> VRAM 0xA9E0 (0x1620 B, every battle)
  -> caller-A chain (per byte, REVERSED stream order: later stream
     entries load first, earlier entries land on top)
  -> per-zone-type record chain CHAINS[T], T = ZONE_OF_BYTE[byte]
     (268 loads over 65 zone types, extracted from the captures)
MAP_ID 0 also inherits the field chunk ROM 0x0816F4BC at VRAM 0x4400.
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

# trace #10: records {37,38,39} are zone 9's chain, 164 is the common
# block's 0xBE00 slice -- neither is a fixed battle load.
FIXED_DMA = [10, 11, 12, 13, 15, 16, 17, 114]
# trace #10: the 0xADC0/0xBC00 EXTRA entries are fragments of the
# common block left visible between byte 4's chain records.
EXTRA_FIXED = [(0x6000, 0x081B2DE4, 512), (0x8000, 0x081B3A8C, 5632),
               (0x9600, 0x081D89A4, 800), (0x9920, 0x081B53AC, 1760)]
BLOCK = (0xA9E0, 0x8180E3C, 0x1620)  # common block, every battle
CHAINS = {
    0: [(0xaa00, 0x81605fc, 1344), (0xb000, 0x815ed1c, 3360)],
    1: [(0xaa00, 0x815fa3c, 960), (0xae00, 0x815fdfc, 1024), (0xb000, 0x81601fc, 1024), (0xb400, 0x81601fc, 1024), (0xbc00, 0x8160f1c, 928)],
    2: [(0xaa00, 0x81605fc, 1344), (0xb000, 0x815ed1c, 3360)],
    3: [(0xaa00, 0x818b7fc, 992), (0xb400, 0x81601fc, 1024), (0xb800, 0x816167c, 1024), (0xbc00, 0x81787dc, 1024)],
    4: [(0xaa00, 0x81612bc, 960), (0xb400, 0x8161a7c, 1024), (0xb800, 0x816167c, 1024), (0xbc00, 0x81638fc, 352)],
    5: [(0xaa00, 0x81605fc, 1344), (0xb000, 0x815ed1c, 3360)],
    6: [(0xaa00, 0x815fa3c, 960), (0xae00, 0x815fdfc, 1024), (0xb000, 0x81601fc, 1024), (0xb400, 0x81601fc, 1024), (0xbc00, 0x8160b3c, 992)],
    7: [(0xaa00, 0x81612bc, 960), (0xae00, 0x817419c, 544), (0xb000, 0x8173dbc, 992), (0xb400, 0x8161a7c, 1024), (0xb800, 0x816167c, 1024), (0xbc00, 0x81787dc, 1024)],
    8: [(0xaa00, 0x815fa3c, 960), (0xb000, 0x81601fc, 1024), (0xb400, 0x81601fc, 1024), (0xb800, 0x816167c, 1024), (0xbc00, 0x8160f1c, 928)],
    9: [(0xaa00, 0x81612bc, 960), (0xb400, 0x8161a7c, 1024), (0xb800, 0x816167c, 1024)],
    10: [(0xaa00, 0x81605fc, 1344), (0xb000, 0x815ed1c, 3360)],
    11: [(0xaa00, 0x815fa3c, 960), (0xae00, 0x815fdfc, 1024), (0xb000, 0x81601fc, 1024), (0xb400, 0x81601fc, 1024), (0xb800, 0x816167c, 1024), (0xba00, 0x8160b3c, 992), (0xbc00, 0x8160f1c, 928)],
    12: [(0xaa00, 0x81612bc, 960), (0xae00, 0x817419c, 544), (0xb000, 0x8173dbc, 992), (0xb400, 0x8161a7c, 1024), (0xb800, 0x816167c, 1024), (0xbc00, 0x81787dc, 1024)],
    13: [(0xaa00, 0x815fa3c, 960), (0xae00, 0x815fdfc, 1024), (0xb000, 0x81601fc, 1024), (0xb400, 0x81601fc, 1024), (0xbc00, 0x8160b3c, 992)],
    14: [(0xaa00, 0x815fa3c, 960), (0xb000, 0x81601fc, 1024), (0xb400, 0x81601fc, 1024), (0xb800, 0x816167c, 1024), (0xbc00, 0x8160f1c, 928)],
    15: [(0xaa00, 0x81612bc, 960), (0xb400, 0x8161a7c, 1024), (0xb800, 0x816167c, 1024), (0xbc00, 0x81638fc, 352)],
    16: [(0xaa00, 0x815fa3c, 960), (0xb000, 0x81601fc, 1024), (0xb400, 0x81601fc, 1024), (0xbc00, 0x8160f1c, 928)],
    17: [(0xaa00, 0x815fa3c, 960), (0xae00, 0x815fdfc, 1024), (0xb000, 0x81601fc, 1024), (0xb400, 0x81601fc, 1024), (0xb800, 0x81756fc, 1024), (0xbc00, 0x8160f1c, 928)],
    18: [(0xaa00, 0x81612bc, 960), (0xb000, 0x8173dbc, 992), (0xb400, 0x8161a7c, 1024), (0xb800, 0x816167c, 1024), (0xbc00, 0x81787dc, 1024)],
    19: [(0xaa00, 0x81605fc, 1344), (0xb000, 0x8175e3c, 672)],
    20: [(0xaa00, 0x81764dc, 512), (0xb000, 0x81760dc, 1024), (0xb400, 0x81601fc, 1024), (0xb800, 0x816167c, 1024), (0xbc00, 0x8160f1c, 928)],
    21: [(0xaa00, 0x81764dc, 512), (0xb000, 0x81760dc, 1024), (0xb400, 0x81601fc, 1024), (0xb800, 0x816167c, 1024), (0xbc00, 0x8160f1c, 928)],
    22: [(0xaa00, 0x81764dc, 512), (0xb000, 0x81760dc, 1024), (0xb400, 0x81601fc, 1024), (0xb800, 0x816167c, 1024), (0xbc00, 0x8160f1c, 928)],
    23: [(0xa000, 0x8178fbc, 512), (0xb000, 0x817dcfc, 992), (0xb400, 0x81601fc, 1024), (0xb800, 0x81756fc, 1024), (0xbc00, 0x817e0dc, 1024)],
    24: [(0xa000, 0x8178fbc, 512), (0xb000, 0x817dcfc, 992), (0xb400, 0x81601fc, 1024), (0xb800, 0x81756fc, 1024), (0xbc00, 0x817e0dc, 1024)],
    25: [(0xaa00, 0x815fa3c, 960), (0xb000, 0x817e4dc, 960), (0xb400, 0x81601fc, 1024), (0xb800, 0x81756fc, 1024), (0xbc00, 0x8160f1c, 928)],
    26: [(0xa000, 0x8178fbc, 512)],
    27: [(0xaa00, 0x815fa3c, 960), (0xb000, 0x817e4dc, 960), (0xb400, 0x81601fc, 1024), (0xb800, 0x81756fc, 1024), (0xbc00, 0x8160f1c, 928)],
    28: [(0xaa00, 0x818b7fc, 992), (0xb000, 0x817eabc, 1024), (0xb400, 0x81601fc, 1024), (0xb800, 0x81756fc, 1024), (0xbc00, 0x817e89c, 544)],
    29: [(0xaa00, 0x818b7fc, 992), (0xb000, 0x817eabc, 1024), (0xb400, 0x81601fc, 1024), (0xb800, 0x81756fc, 1024), (0xbc00, 0x817e89c, 544)],
    30: [(0xaa00, 0x8161f7c, 800), (0xb000, 0x817f85c, 1024), (0xb800, 0x816167c, 1024)],
    31: [(0xaa00, 0x8161f7c, 800), (0xb000, 0x817f85c, 1024), (0xb800, 0x816167c, 1024)],
    32: [(0xaa00, 0x8161f7c, 800), (0xb000, 0x817f85c, 1024), (0xb800, 0x816167c, 1024)],
    33: [(0xa000, 0x8178fbc, 512), (0xb000, 0x819107c, 896), (0xb400, 0x81601fc, 1024)],
    34: [(0xaa00, 0x81605fc, 1344), (0xb000, 0x8173dbc, 992), (0xb400, 0x8161a7c, 1024), (0xbc00, 0x81787dc, 1024)],
    35: [(0xaa00, 0x81605fc, 1344), (0xb000, 0x8173dbc, 992), (0xb400, 0x8161a7c, 1024), (0xbc00, 0x81787dc, 1024)],
    36: [(0xb000, 0x8177b5c, 672), (0xb400, 0x8161a7c, 1024), (0xb800, 0x816167c, 1024)],
    37: [(0xaa00, 0x815fa3c, 960), (0xae00, 0x815fdfc, 1024), (0xb000, 0x81601fc, 1024), (0xb400, 0x81601fc, 1024), (0xbc00, 0x8160b3c, 992)],
    38: [(0xa000, 0x8178fbc, 512), (0xb000, 0x817dcfc, 992), (0xb400, 0x81601fc, 1024), (0xb800, 0x817e89c, 544), (0xbc00, 0x819769c, 928)],
    39: [(0xaa00, 0x81612bc, 960), (0xae00, 0x8161e7c, 256), (0xb000, 0x8177b5c, 672), (0xb400, 0x8161a7c, 1024), (0xbc00, 0x81787dc, 1024)],
    40: [(0xaa00, 0x81612bc, 960), (0xae00, 0x8161e7c, 256), (0xb000, 0x8177b5c, 672), (0xb400, 0x8161a7c, 1024), (0xbc00, 0x8160b3c, 992)],
    41: [(0xaa00, 0x81612bc, 960), (0xae00, 0x8161e7c, 256), (0xb000, 0x8161a7c, 1024), (0xb400, 0x8161a7c, 1024), (0xb800, 0x816167c, 1024), (0xbc00, 0x81887dc, 832)],
    42: [(0xaa00, 0x81612bc, 960), (0xae00, 0x8161e7c, 256), (0xb000, 0x8161a7c, 1024), (0xb400, 0x8161a7c, 1024), (0xb800, 0x816167c, 1024), (0xbc00, 0x81887dc, 832)],
    43: [(0xaa00, 0x81764dc, 512), (0xac00, 0x8160b3c, 992), (0xb000, 0x81760dc, 1024), (0xb400, 0x81601fc, 1024), (0xb800, 0x81756fc, 1024), (0xbc00, 0x815fdfc, 1024)],
    44: [(0xaa00, 0x81612bc, 960), (0xb000, 0x817e4dc, 960), (0xb400, 0x81601fc, 1024)],
    45: [(0xa000, 0x8178fbc, 512), (0xae00, 0x8175e3c, 672), (0xb000, 0x81601fc, 1024), (0xb400, 0x81601fc, 1024)],
    46: [(0xaa00, 0x818b7fc, 992), (0xb000, 0x817f85c, 1024), (0xb400, 0x81601fc, 1024), (0xb800, 0x816167c, 1024)],
    47: [(0xaa00, 0x81605fc, 1344), (0xb000, 0x817419c, 544), (0xb800, 0x816167c, 1024), (0xbc00, 0x818245c, 544)],
    48: [(0xaa00, 0x81605fc, 1344), (0xb000, 0x817419c, 544), (0xb800, 0x816167c, 1024), (0xbc00, 0x818245c, 544)],
    49: [(0xaa00, 0x81605fc, 1344), (0xb000, 0x817419c, 544), (0xb800, 0x816167c, 1024), (0xbc00, 0x818245c, 544)],
    50: [(0xaa00, 0x818b7fc, 992), (0xb000, 0x817eabc, 1024), (0xb400, 0x81601fc, 1024), (0xb800, 0x81756fc, 1024), (0xbc00, 0x817e89c, 544)],
    51: [(0xb800, 0x816167c, 1024), (0xbc00, 0x818245c, 544)],
    52: [(0xaa00, 0x815fa3c, 960), (0xb000, 0x817419c, 544), (0xb400, 0x81601fc, 1024), (0xb800, 0x816167c, 1024), (0xbc00, 0x818245c, 544)],
    53: [(0xa000, 0x8178fbc, 512), (0xb000, 0x817dcfc, 992), (0xb400, 0x81601fc, 1024), (0xb800, 0x817e89c, 544), (0xbc00, 0x819769c, 928)],
    54: [(0xaa00, 0x815fa3c, 960), (0xb000, 0x81601fc, 1024), (0xb400, 0x81601fc, 1024), (0xb800, 0x816167c, 1024), (0xbc00, 0x818245c, 544)],
    55: [(0xaa00, 0x818b7fc, 992), (0xb000, 0x81601fc, 1024), (0xb400, 0x81601fc, 1024)],
    56: [(0xaa00, 0x815fa3c, 960), (0xae00, 0x815fdfc, 1024), (0xb000, 0x817dcfc, 992), (0xb400, 0x81601fc, 1024), (0xbc00, 0x817ca1c, 480)],
    57: [],
    58: [(0xaa00, 0x819769c, 928), (0xae00, 0x8197b3c, 448), (0xb000, 0x81760dc, 1024), (0xb400, 0x81601fc, 1024), (0xb800, 0x816167c, 1024), (0xbc00, 0x818245c, 544)],
    59: [(0xa600, 0x8197cfc, 2112)],
    60: [(0xa600, 0x8197cfc, 2112)],
    61: [(0xaa00, 0x815fa3c, 960), (0xb000, 0x817e4dc, 960), (0xb400, 0x81601fc, 1024), (0xb800, 0x81756fc, 1024), (0xbc00, 0x8160f1c, 928)],
    63: [],
    64: [(0xaa00, 0x818b7fc, 992), (0xb000, 0x817eabc, 1024), (0xb400, 0x81601fc, 1024), (0xb800, 0x81756fc, 1024), (0xbc00, 0x817e89c, 544)],
    65: [(0xaa00, 0x81764dc, 512), (0xac00, 0x8160b3c, 992), (0xb000, 0x81760dc, 1024), (0xb400, 0x81601fc, 1024), (0xb800, 0x81756fc, 1024), (0xbc00, 0x815fdfc, 1024)],
}

def layers_for(mid, b, use_B=True):
    L = [(a, s, n) for a, s, n in BOOT]
    if use_B:
        L += [(0x4000 + c['dest'], c['rom_src'], c['size']) for c in P.tiles_B(mid)]
    for i in FIXED_DMA:
        src, size = rec_data(i)
        L.append((DMA[i], src, size))
    L += EXTRA_FIXED
    L.append(BLOCK)
    L += [(0x4000 + c['dest'], c['rom_src'], c['size'])
          for c in reversed(P.tiles_A(b))]
    L += CHAINS.get(ZONE_OF_BYTE[b], [])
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
