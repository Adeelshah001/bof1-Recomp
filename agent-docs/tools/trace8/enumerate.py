#!/usr/bin/env python3
"""Trace #8: enumerate the full battle configuration space of BoF (GBA).

Q1: script byte sources (path A / path B / scripted call sites / dynamic).
Q3: per-MAP_ID battle config + distinct battle LOOKS.

Byte sources (all decoded in traces #7/#8):
- path A (scene byte +0xA0 == 0): byte = ROM table 0x0815172C[obj+0x3E]
  (area code), or 4 via the region check 0x080754EC, or 1 via two
  special cases (MAP_ID 287; [0x030045B2]==6 with flag 0xB2 clear).
- path B (+0xA0 == 3): per-map branches in 0x0807505C, else fallback
  0x080753F0: byte = ROM table 0x0815173C[MAP_ID*2 + (area!=0)].
- scripted: ~53 call sites pass a constant u16 to 0x08072CC4.
- dynamic sites: 0x3A|areacode, 0x52|{62,63,64}, 0x00, 0x07.
Encounter gate per MAP_ID: ROM 0x08153C15[MAP_ID] (0 = no battles).

A LOOK = (zone type T, tile assembly, effective palette banks 3-5).
Tile assembly = caller-B chain (per MAP_ID) + caller-A chain (per
byte) + the fixed battle-entry DMA record set (trace #8 Q2: identical
in 5 independent battle captures).
Effective palette = pal_B(MAP_ID) shadow with pal_A(byte) applied.
"""
import sys, json, hashlib, re
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace7')
import pairing as P

ROMB = open('/home/hatch/workspace/bof-drive-assessment/roms/bof1_improved_usa.gba','rb').read()
def u8(a): return ROMB[a - 0x08000000]
def sha(b): return hashlib.sha1(b).hexdigest()[:12]

ZONE_TABLE = 0x08150B3F
GATE_TABLE = 0x08153C15
TABLE_A = 0x0815172C     # path A: indexed by area code byte
TABLE_B = 0x0815173C     # path B fallback: indexed by MAP_ID*2+bit
FLAG_TABLE = 0x080F92D4  # per-MAP_ID flags; >>4 = field descriptor
DMA_SET = [10, 11, 12, 13, 15, 16, 17, 37, 38, 39, 114, 164]

# ---------- byte-level data ----------
def byte_info(b):
    writes = P.pal_A(b)
    total = sum(n for _, _, n in writes)
    covered = set()
    for d, _, n in writes:
        for off in range(d, d + n, 32):
            covered.add(off // 32)   # bank number (dest 0x60 = bank 3)
    chain = P.tiles_A(b)
    asig = tuple((c['subindex'], c['dest'], c['size']) for c in chain)
    return dict(byte=b, T=u8(ZONE_TABLE + b), palA_total=total,
                palA_banks=sorted(covered), palA=writes,
                tilesA_sig=asig, tilesA=[c['subindex'] for c in chain])

# ---------- map-level data ----------
def map_info(mid):
    pb = P.pal_B(mid)
    tb = P.tiles_B(mid)
    return dict(mid=mid, gate=u8(GATE_TABLE + mid),
                descriptor=u8(FLAG_TABLE + mid) >> 4,
                flag7=u8(FLAG_TABLE + mid) & 7,
                palB_sig=sha(P.palette_shadow([pb])),
                palB=pb,
                tilesB_sig=tuple((c['subindex'], c['dest'], c['size']) for c in tb),
                tilesB=[c['subindex'] for c in tb])

def eff_pal345(mid_pb, byte_writes):
    sh = P.palette_shadow([mid_pb, byte_writes])
    return sh[0x60:0xC0]

# ---------- scripted sites ----------
def scripted_sites():
    txt = open('/home/hatch/workspace/bof-drive-assessment/tools/trace8/sites_raw.txt').read()
    out = []
    for block in txt.split('--- site ')[1:]:
        site = int(block.split('\n', 1)[0], 16)
        pools = re.findall(r'pool=0x([0-9a-f]+)', block)
        if not pools: continue
        v = int(pools[-1], 16)
        if v <= 0xFFFF:
            out.append((site, v))
    return out

def main():
    bytes_info = {b: byte_info(b) for b in range(256)}
    maps_info = {m: map_info(m) for m in range(496)}

    tableA_vals = sorted(set(ROMB[TABLE_A - 0x08000000 + i] for i in range(256)))
    pathA = sorted(set(tableA_vals) | {1, 4})
    tableB = {}
    for m in range(496):
        tableB[m] = sorted(set([ROMB[TABLE_B - 0x08000000 + 2 * m],
                                ROMB[TABLE_B - 0x08000000 + 2 * m + 1]]))
    pathB_branch = {200: [44], 232: [61, 92], 233: [61, 92], 234: [61, 92],
                    235: [61, 92], 236: [63], 171: [35], 172: [35], 173: [35],
                    174: [35], 175: [35], 176: [35], 177: [35],
                    216: [41, 43], 217: [41, 43], 218: [41, 43], 219: [41, 43],
                    220: [41, 43], 221: [41, 43], 222: [41, 43], 223: [41, 43],
                    493: [71, 99]}
    sites = scripted_sites()
    scripted = sorted(set(v >> 8 for _, v in sites))
    dynamic = [0x3A, 0x52, 0x00, 0x07]

    # ---------- looks from random encounters ----------
    looks = {}
    def add_look(mid, b, source):
        bi, mi = bytes_info[b], maps_info[mid]
        pal = eff_pal345(mi['palB'], bi['palA'])
        key = (bi['T'], mi['tilesB_sig'], bi['tilesA_sig'], sha(pal))
        L = looks.setdefault(key, dict(T=bi['T'], byte=b, mid=mid,
                                       pal345=pal.hex(), pairs=[]))
        L['pairs'].append((mid, b, source))

    n_pairs = 0
    for mid, mi in maps_info.items():
        if mi['gate'] == 0: continue
        for b in pathA:
            add_look(mid, b, 'pathA'); n_pairs += 1
        pb = pathB_branch.get(mid, tableB[mid])
        for b in pb:
            add_look(mid, b, 'pathB'); n_pairs += 1

    # ---------- scripted/dynamic bytes: pal_B independence ----------
    tier2 = []
    for b in sorted(set(scripted) | set(dynamic)):
        bi = bytes_info[b]
        full = bi['palA_banks'] == [3, 4, 5] and bi['palA_total'] >= 96
        tier2.append(dict(byte=b, T=bi['T'], palA_total=bi['palA_total'],
                          palA_banks=bi['palA_banks'], tilesA=bi['tilesA'],
                          palB_independent=full))

    out = dict(
        pathA_bytes=pathA, tableA_values=tableA_vals,
        pathB_branch={str(k): v for k, v in pathB_branch.items()},
        scripted_sites=[(hex(s), hex(v)) for s, v in sites],
        scripted_bytes=scripted, dynamic_bytes=dynamic,
        n_random_pairs=n_pairs, n_looks_random=len(looks),
        looks=[dict(T=L['T'], byte=L['byte'], mid=L['mid'],
                    pal345=L['pal345'], n_pairs=len(L['pairs']),
                    pairs=L['pairs'][:8]) for L in looks.values()],
        tier2=tier2,
        bytes={str(b): dict(T=bi['T'], palA_total=bi['palA_total'],
                            palA_banks=bi['palA_banks'], tilesA=bi['tilesA'])
               for b, bi in bytes_info.items()},
        maps={str(m): dict(gate=mi['gate'], descriptor=mi['descriptor'],
                           flag7=mi['flag7'], palB=mi['palB_sig'],
                           tilesB=mi['tilesB'])
              for m, mi in maps_info.items()},
    )
    with open('/home/hatch/workspace/bof-drive-assessment/tools/trace8/enumerate.json', 'w') as f:
        json.dump(out, f, indent=1)
    print(f'pathA bytes ({len(pathA)}): {pathA}')
    print(f'scripted sites parsed: {len(sites)}, distinct bytes ({len(scripted)}): {scripted}')
    print(f'random-encounter (map,byte) pairs: {n_pairs}')
    print(f'DISTINCT RANDOM-ENCOUNTER LOOKS: {len(looks)}')
    t2dep = [t for t in tier2 if not t['palB_independent']]
    print(f'tier2 (scripted/dynamic) bytes: {len(tier2)}, pal_B-dependent: {[t["byte"] for t in t2dep]}')

if __name__ == '__main__':
    main()
