#!/usr/bin/env python3
"""Trace #10 audit: for every delivered battlelook, re-render with
the FIXED assembly (enumerate3.layers_for after the trace-#10 fix)
and count pixels differing from the delivered PNG. A look is
SCRAMBLED if its delivered render differs at all; severity = the
differing-pixel count. Also count distinct fixed renders.
Run AFTER extract_chains.py + the layers_for fix."""
import sys, os, json, hashlib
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

man = json.load(open(f'{OUT}/manifest.json'))
rows, fixed_hashes = [], {}
for m in man:
    n, T, b = m['n'], m['T'], m['byte']
    mid = m['mid'] if m['mid'] is not None else 0
    use_B = m['mid'] is not None
    vram, pal = assemble(mid, b, use_B)
    img = render(ground_of(T), vram, pal)
    old = Image.open(f"{OUT}/{m['file']}").convert('RGB')
    diff = sum(1 for x in range(240) for y in range(160)
               if img.getpixel((x, y)) != old.getpixel((x, y)))
    h = hashlib.sha1(img.tobytes()).hexdigest()[:12]
    fixed_hashes.setdefault(h, []).append(n)
    rows.append(dict(n=n, file=m['file'], T=T, mid=m['mid'], byte=b,
                     diff_px=diff, scrambled=diff > 0))
    print(f"look {n:3d} T={T:2d} mid={m['mid']} byte={b:3d}: {diff:6d} px differ"
          f"{'  SCRAMBLED' if diff else ''}", flush=True)
wrong = [r for r in rows if r['scrambled']]
print(f"\nTOTAL {len(rows)} looks: {len(wrong)} scrambled, "
      f"{len(rows) - len(wrong)} clean")
print(f"distinct fixed renders among the 108: {len(fixed_hashes)}")
json.dump(dict(rows=rows, n_wrong=len(wrong),
               distinct_fixed=len(fixed_hashes),
               fixed_groups={h: v for h, v in fixed_hashes.items() if len(v) > 1}),
          open(f'{BASE}/tools/trace10/audit.json', 'w'), indent=1)
print('audit.json written')
