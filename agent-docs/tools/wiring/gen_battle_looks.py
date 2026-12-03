#!/usr/bin/env python3
"""Generate src/battle_looks_data.h for the battle-wiring change.

Emits, for the 108 battle looks of BATTLE_CONFIG (fixed assembly,
trace #10):
  * kPairByte/kPairLook + kMapPairBegin: (MAP_ID, script byte) ->
    look, for the reachable random-encounter pairs (8,238 path
    adds in the enumeration of tools/trace8/enumerate3.py, deduped
    to unique (map, byte) pairs here; per-look pair counts are
    checked against battlelooks/manifest.json).
  * kMargins[look][map_row][slot]: the wide scene's margin tilemap
    entries from tools/widebuild's extended tilemap (ext cols
    0,1,2,3,34,35,36,37 -> slots 0..7 = window cols -4..-1, 30..33).
    Only entries are shipped: the PPU renders them with the LIVE
    battle's tiles and palette, so the margins match the live
    palette in every day/night blend state (trace #9) by
    construction, and the dark twins (same tilemap, blended
    palette) need no separate data.
  * kCentreHash[look]: FNV-1a-64 over the look's centre window
    entries (ground rows 0..19 x cols 1..30, u16 LE). The runtime
    re-computes it over the live BG2 window and only engages the
    authored margins on a match; anything else keeps the mirror
    fallback.

Gate: every regenerated wide render (108 bright + 85 dark) must
match the approved PNG in assets/battle-backgrounds/wide/ at 0 px
before the header is written.

Run from the assessment workspace; writes the header into the repo
staging tree (path below). No ROM data is emitted: margin entries
are tilemap indices into graphics the game itself loads.
"""
import sys, os, json, random, struct

BASE = '/home/hatch/workspace/bof-drive-assessment'
for p in ('tools/trace7', 'tools', 'tools/trace8', 'tools/trace9',
          'tools/widebuild'):
    sys.path.insert(0, f'{BASE}/{p}')
import enumerate3 as E3
from build_wide import assemble, ground_of, parse_grid, extend_grid, render_wide
from render_dark_twins import dark_pal
from PIL import Image

LOOKS = f'{BASE}/assets/battle-backgrounds/battlelooks'
WIDE = f'{BASE}/assets/battle-backgrounds/wide'
OUT = '/home/hatch/workspace/bof1r-repo/src/battle_looks_data.h'
EXT_COLS = (0, 1, 2, 3, 34, 35, 36, 37)  # slots 0..7

def fnv1a(entries):
    h = 14695981039346656037
    for e in entries:
        for byte in (e & 0xFF, (e >> 8) & 0xFF):
            h ^= byte
            h = (h * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    return h

def main():
    man = json.load(open(f'{LOOKS}/manifest.json'))
    assert len(man) == 108

    # ---- (MAP_ID, byte) -> look, enumerate3's enumeration ----
    repkey = {}
    for e in man:
        if e['n_pairs'] > 0:
            k, _ = E3.look_key(e['mid'], e['byte'], True)
            assert k not in repkey
            repkey[k] = e['n'] - 1
    assert len(repkey) == 85
    E = E3.E
    branch = {int(k): v for k, v in E['pathB_branch'].items()}
    pair_begin, pair_byte, pair_look = [0], [], []
    counts = {}
    for mid in range(496):
        if E['maps'][str(mid)]['gate'] != 0:
            bs = list(E['pathA_bytes'])
            t3 = sorted(set([E3.ROMB[0x0815173C - 0x08000000 + 2 * mid],
                             E3.ROMB[0x0815173C - 0x08000000 + 2 * mid + 1]]))
            bs += branch.get(mid, t3)
            seen = {}
            for b in bs:
                k, _ = E3.look_key(mid, b, True)
                seen[b] = repkey[k]
                # manifest n_pairs counts every add (a byte reachable
                # via both paths counts twice); the emitted table
                # dedupes, since a duplicate adds no information.
                counts[repkey[k]] = counts.get(repkey[k], 0) + 1
            for b in sorted(seen):
                pair_byte.append(b)
                pair_look.append(seen[b])
        pair_begin.append(len(pair_byte))
    assert sum(counts.values()) == 8238, sum(counts.values())
    for e in man:
        if e['n_pairs'] > 0:
            assert counts.get(e['n'] - 1, 0) == e['n_pairs'], e['n']
    print(f'pairs: 8238 adds OK ({len(pair_byte)} unique), '
          f'per-look counts match manifest')

    # ---- scripted-only looks: no (MAP_ID, byte) pair, keyed by byte alone ----
    scripted = sorted((e for e in man if e['n_pairs'] == 0),
                      key=lambda e: e['byte'])
    assert len(scripted) == 23, len(scripted)
    assert len({e['byte'] for e in scripted}) == 23
    scripted_byte = [e['byte'] for e in scripted]
    scripted_look = [e['n'] - 1 for e in scripted]

    # ---- per-look margins + centre hash, with the PNG gate ----
    margins, hashes = [], []
    checked = 0
    for e in man:
        n, T, mid, b = e['n'], e['T'], e['mid'], e['byte']
        use_B = mid is not None
        grid = parse_grid(ground_of(T))
        seed = 7919 * n + 131 * T + (b or 0) + (mid or 0)
        ext = extend_grid(grid, random.Random(seed))
        margins.append([[ext[r][c] for c in EXT_COLS] for r in range(32)])
        hashes.append(fnv1a(grid[r][c] for r in range(20) for c in range(1, 31)))
        vram, pal = assemble(mid if use_B else 0, b, use_B)
        for dark in ((False, True) if e['n_pairs'] > 0 else (False,)):
            p = dark_pal(pal) if dark else pal
            img = render_wide(ext, vram, p)
            fn = (f'look{n:02d}_dark_wide_284.png' if dark
                  else e['file'][:-4] + '_wide_284.png')
            ref = Image.open(f'{WIDE}/{fn}').convert('RGB')
            diff = sum(1 for x in range(284) for y in range(160)
                       if img.getpixel((x, y)) != ref.getpixel((x, y)))
            assert diff == 0, f'look {n} dark={dark}: regen diff {diff}'
            checked += 1
    print(f'wide PNG gate: {checked}/193 renders pixel-identical')

    # ---- emit the header ----
    def u16s(vals, per=8):
        out = []
        for i in range(0, len(vals), per):
            out.append(','.join(f'0x{v:04X}' for v in vals[i:i + per]))
        return ',\n    '.join(out)
    L = []
    L.append('#pragma once')
    L.append('// Battle look data for authored wide battle margins.')
    L.append('// GENERATED by agent-docs/tools/wiring/gen_battle_looks.py')
    L.append('// from the fixed-assembly pipeline (trace #10) — do not')
    L.append('// hand-edit. Contents: (MAP_ID, script byte) -> look pair')
    L.append('// table (8,238 path adds, 7,887 unique), per-look')
    L.append('// from the approved wide scenes (tile indices only; the')
    L.append('// live battle supplies tiles + palette), and per-look')
    L.append('// centre-window hashes the runtime verifies before')
    L.append('// engaging authored margins (mirror fallback otherwise).')
    L.append('// Plus kScriptedByte/kScriptedLook: byte -> look for the')
    L.append('// 23 scripted-only looks (no random-encounter pair).')
    L.append('')
    L.append('#include <cstdint>')
    L.append('')
    L.append('namespace bof1r {')
    L.append('namespace battle_looks {')
    L.append('')
    L.append('inline constexpr int kLookCount = 108;')
    L.append(f'inline constexpr int kPairCount = {len(pair_byte)};')
    L.append('')
    L.append('// FNV-1a-64 over the centre window entries (rows 0..19,')
    L.append('// cols 1..30 of the ground tilemap, u16 LE, row-major).')
    L.append('inline constexpr std::uint64_t kCentreHash[kLookCount] = {')
    for i in range(0, 108, 4):
        L.append('    ' + ','.join(f'0x{h:016X}ULL' for h in hashes[i:i + 4]) + ',')
    L.append('};')
    L.append('')
    L.append('// Margin tilemap entries [look][map row 0..31][slot];')
    L.append('// slot 0..3 = window cols -4..-1, slot 4..7 = cols 30..33')
    L.append('// (extended-tilemap cols 0,1,2,3,34,35,36,37).')
    L.append('inline constexpr std::uint16_t kMargins[kLookCount][32][8] = {')
    for li, rows in enumerate(margins):
        L.append(f'    {{  // look {li + 1}')
        for r in rows:
            L.append('    {' + u16s(r) + '},')
        L.append('    },')
    L.append('};')
    L.append('')
    L.append('// Pair table: for MAP_ID m, entries')
    L.append('// kMapPairBegin[m]..kMapPairBegin[m+1] of')
    L.append('// (kPairByte, kPairLook), sorted by byte; look is 0-based.')
    L.append('inline constexpr std::uint16_t kMapPairBegin[497] = {')
    for i in range(0, 497, 12):
        L.append('    ' + ','.join(str(v) for v in pair_begin[i:i + 12]) + ',')
    L.append('};')
    L.append('inline constexpr std::uint8_t kPairByte[kPairCount] = {')
    for i in range(0, len(pair_byte), 24):
        L.append('    ' + ','.join(str(v) for v in pair_byte[i:i + 24]) + ',')
    L.append('};')
    L.append('inline constexpr std::uint8_t kPairLook[kPairCount] = {')
    for i in range(0, len(pair_look), 24):
        L.append('    ' + ','.join(str(v) for v in pair_look[i:i + 24]) + ',')
    L.append('};')
    L.append('')
    L.append('// Scripted-scene table: byte -> look (0-based) for the')
    L.append('// scripted-only looks (manifest n_pairs == 0), sorted')
    L.append('// by byte. The byte alone does not identify a scene:')
    L.append('// the runtime must also verify kCentreHash[look].')
    L.append(f'inline constexpr int kScriptedCount = {len(scripted_byte)};')
    L.append('inline constexpr std::uint8_t kScriptedByte[kScriptedCount] = {')
    for i in range(0, len(scripted_byte), 12):
        L.append('    ' + ','.join(str(v) for v in scripted_byte[i:i + 12]) + ',')
    L.append('};')
    L.append('inline constexpr std::uint8_t kScriptedLook[kScriptedCount] = {')
    for i in range(0, len(scripted_look), 12):
        L.append('    ' + ','.join(str(v) for v in scripted_look[i:i + 12]) + ',')
    L.append('};')
    L.append('')
    L.append('}  // namespace battle_looks')
    L.append('}  // namespace bof1r')
    L.append('')
    text = '\n'.join(L)
    with open(OUT, 'w') as f:
        f.write(text)
    nbytes = 108 * 32 * 8 * 2 + 108 * 8 + 497 * 2 + len(pair_byte) * 2
    print(f'wrote {OUT}: {len(text)} bytes of C++ source, '
          f'{nbytes} bytes of data (margins {108 * 32 * 8 * 2}, '
          f'hashes {108 * 8}, pair table {497 * 2 + len(pair_byte) * 2})')

if __name__ == '__main__':
    main()
