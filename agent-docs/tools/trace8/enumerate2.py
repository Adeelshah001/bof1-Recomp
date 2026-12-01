#!/usr/bin/env python3
"""Trace #8, pass 2: pixel-level battle LOOKS.

A look is what the player sees of the ground: for the descriptor-6
uniform-zone ground of zone type T, take only the tiles and palette
banks the ground actually references; two configs are the same look
iff those referenced tile bytes and palette entries are identical.
Tile layers resolve B chain -> A chain -> battle DMA set (fixed).
"""
import sys, json, hashlib
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace7')
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
import pairing as P
from decode_map import uniform_zone_ground

def sha(b): return hashlib.sha1(b).hexdigest()[:12]
ROMB = open('/home/hatch/workspace/bof-drive-assessment/roms/bof1_improved_usa.gba', 'rb').read()
def u8(a): return ROMB[a - 0x08000000]
DATA = 0x0815327C
RECORDS = 0x0819D980
DMA = {10: 0x4A00, 11: 0x5000, 12: 0x6000, 13: 0x6E00, 15: 0x7E00,
       16: 0x5C00, 17: 0x7600, 37: 0xAA00, 38: 0xB800, 39: 0xB400,
       114: 0x7C00, 164: 0xBE00}

def rec_data(i):
    r = RECORDS + i * 6
    src = P.u8(r) | (P.u8(r + 1) << 8) | (P.u8(r + 2) << 16)
    return DATA + src, P.u16(r + 4)

def chain_layers(chain):
    """(vram_addr, rom_src, size) per record of a loader chain."""
    return [(0x4000 + c['dest'], c['rom_src'], c['size']) for c in chain]

DMA_LAYERS = []
for i, dest in DMA.items():
    src, size = rec_data(i)
    DMA_LAYERS.append((dest, src, size))

# ---- grounds + referenced sets per zone type (descriptor 6) ----
ZONE_OF_BYTE = {b: u8(0x08150B3F + b) for b in range(256)}
_E = json.load(open('/home/hatch/workspace/bof-drive-assessment/tools/trace8/enumerate.json'))
_reach = set(_E['pathA_bytes']) | set(_E['scripted_bytes']) | set(_E['dynamic_bytes'])
for _v in _E['pathB_branch'].values(): _reach |= set(_v)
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
        tiles.add(cell & 0x3FF)
        banks.add((cell >> 12) & 0xF)
    grounds[T] = dict(ground=g, tiles=tiles, banks=banks)
print(f'zone types: {len(grounds)}', flush=True)

def resolve_tiles(T, layers):
    """Referenced tile bytes for ground T under the layer stack."""
    ref = grounds[T]['tiles']
    got = {}
    for addr, src, size in layers:
        lo = (addr - 0x4000) // 32
        for t in range(lo, lo + size // 32):
            if t in ref:
                got[t] = P.rom(src + (t - lo) * 32, 32)
    missing = ref - set(got)
    blob = b''.join(got[t] for t in sorted(ref & set(got)))
    return sha(blob), missing

def look_key(mid, b, use_B=True):
    T = ZONE_OF_BYTE[b]
    layers = []
    if use_B: layers += chain_layers(P.tiles_B(mid))
    layers += chain_layers(P.tiles_A(b))
    layers += DMA_LAYERS
    th, missing = resolve_tiles(T, layers)
    sh = P.palette_shadow([P.pal_B(mid) if use_B else [], P.pal_A(b)])
    banks = grounds[T]['banks']
    pal = b''.join(sh[k * 32:(k + 1) * 32] for k in sorted(banks))
    return (T, th, sha(pal)), missing

def main():
    E = json.load(open('/home/hatch/workspace/bof-drive-assessment/tools/trace8/enumerate.json'))
    pathA = E['pathA_bytes']
    branch = {int(k): v for k, v in E['pathB_branch'].items()}
    looks = {}
    def add(mid, b, src):
        key, missing = look_key(mid, b)
        L = looks.setdefault(key, dict(T=key[0], rep=(mid, b), pairs=[],
                                       uncovered=sorted(missing)))
        L['pairs'].append((mid, b, src))
    for mid in range(496):
        if E['maps'][str(mid)]['gate'] == 0: continue
        for b in pathA: add(mid, b, 'pathA')
        t3 = set()
        for m2 in (2 * mid, 2 * mid + 1):
            t3.add(ROMB[0x0815173C - 0x08000000 + m2])
        for b in branch.get(mid, sorted(t3)): add(mid, b, 'pathB')
    print(f'DISTINCT PIXEL-LEVEL RANDOM-ENCOUNTER LOOKS: {len(looks)}')
    full = [L for L in looks.values() if not L['uncovered']]
    print(f'  fully tile-covered by B+A+DMA: {len(full)}; with uncovered tiles: {len(looks) - len(full)}')
    # tier 2: scripted/dynamic bytes without a host map (B chain absent)
    tier2 = {}
    for t in E['tier2']:
        b = t['byte']
        key, missing = look_key(0, b, use_B=False)
        tier2[b] = dict(T=key[0], key=sha(str(key).encode()),
                        uncovered=sorted(missing), palB_independent=t['palB_independent'])
    out = dict(n_looks=len(looks),
               looks=[dict(T=L['T'], mid=L['rep'][0], byte=L['rep'][1],
                           n_pairs=len(L['pairs']), pairs=L['pairs'][:6],
                           uncovered=L['uncovered']) for L in looks.values()],
               tier2={str(k): v for k, v in tier2.items()})
    with open('/home/hatch/workspace/bof-drive-assessment/tools/trace8/looks.json', 'w') as f:
        json.dump(out, f, indent=1)
    print(f'tier2 bytes resolved: {len(tier2)}')

if __name__ == '__main__':
    main()
