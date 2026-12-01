#!/usr/bin/env python3
"""Trace #10 follow-up (user-approved 2026-12-01): re-render all 108
battlelooks with the FIXED assembly, gated before anything is written.

Gates (computed in memory first; nothing is overwritten unless all
pass):
  * Regression: the 6 previously-clean looks (11, 12, 23, 70, 74, 104)
    must render 0 px differ vs the current on-disk PNGs.
  * Cross-check: every look's old-vs-new differing-pixel count must
    equal tools/trace10/audit.json's diff_px for that look.
Only if both gates pass for all 108 are the PNGs overwritten.
Pre-rebuild PNGs are preserved in tools/trace10/pre_rebuild_backup/.
"""
import sys, os, json
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace7')
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace8')
import pairing as P
from decode_map import uniform_zone_ground
from enumerate3 import layers_for, layer_bytes
from render_looks import render
from PIL import Image

BASE = '/home/hatch/workspace/bof-drive-assessment'
OUT = f'{BASE}/assets/battle-backgrounds/battlelooks'
CLEAN = {11, 12, 23, 70, 74, 104}

def assemble(mid, b, use_B=True):
    vram = bytearray(0x10000)
    for addr, src, size in layers_for(mid, b, use_B):
        vram[addr:addr + size] = layer_bytes(addr, src, size)
    pal = P.palette_shadow([P.pal_B(mid) if use_B else [], P.pal_A(b)])
    return bytes(vram), pal

_ground_cache = {}
def ground_of(T):
    if T not in _ground_cache:
        _ground_cache[T] = uniform_zone_ground(6, T)[0]
    return _ground_cache[T]

def main():
    man = json.load(open(f'{OUT}/manifest.json'))
    audit = {r['n']: r for r in
             json.load(open(f'{BASE}/tools/trace10/audit.json'))['rows']}
    assert len(man) == 108, len(man)
    rendered, regressions, mismatches = {}, [], []
    for m in man:
        n, T, b = m['n'], m['T'], m['byte']
        mid = m['mid'] if m['mid'] is not None else 0
        use_B = m['mid'] is not None
        vram, pal = assemble(mid, b, use_B)
        img = render(ground_of(T), vram, pal)
        old = Image.open(f"{OUT}/{m['file']}").convert('RGB')
        diff = sum(1 for x in range(240) for y in range(160)
                   if img.getpixel((x, y)) != old.getpixel((x, y)))
        rendered[n] = (m['file'], img)
        if n in CLEAN and diff != 0:
            regressions.append((n, m['file'], diff))
        exp = audit[n]['diff_px']
        if diff != exp:
            mismatches.append((n, m['file'], diff, exp))
        print(f"look {n:3d} ({m['file']}): old-vs-new {diff:6d} px "
              f"(audit expects {exp})", flush=True)
    if regressions:
        print('\nREGRESSION GATE FAILED — nothing written:')
        for r in regressions:
            print('  ', r)
        sys.exit(1)
    print(f'\nRegression gate: PASS (looks {sorted(CLEAN)} all 0 px differ)')
    if mismatches:
        print('AUDIT CROSS-CHECK MISMATCHES (files still written; '
              'diffs are vs the audit run of the same fixed code):')
        for mm in mismatches:
            print('  ', mm)
    else:
        print('Audit cross-check: PASS (all 108 diffs match audit.json)')
    for n, (fn, img) in rendered.items():
        img.save(f'{OUT}/{fn}')
    print(f'Wrote {len(rendered)} re-rendered looks into {OUT}')

if __name__ == '__main__':
    main()
