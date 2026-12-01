#!/usr/bin/env python3
"""Wide-set rebuild from the FIXED centres (trace #10, user-approved
2026-12-01). Builds 284x160 tile-method wide maps for ALL 108 bright
looks (including 74/80/81/97, skipped by the first tile batch) and
the 85 dark twins, using build_wide.py's extension/render machinery
on top of the fixed enumerate3 assembly.

Per-map gates: (a) centre crop (x=22..261) vs the Phase-A source PNG
= 0 px differ; (b) margin tile indices 100% within the look's own
tile-index set. Results land in wide/fixed_state.json; the caller
appends the PROGRESS.md section. Determinism spot-check: looks 1,
39 (bright) and 23 (dark) are rebuilt a second time in memory and
must match the saved files byte-for-byte.
"""
import sys, os, json, random, hashlib
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace7')
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace8')
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace9')
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/widebuild')
from build_wide import assemble, ground_of, parse_grid, extend_grid, render_wide
from render_dark_twins import dark_pal
from PIL import Image

BASE = '/home/hatch/workspace/bof-drive-assessment'
LOOKS_DIR = f'{BASE}/assets/battle-backgrounds/battlelooks'
WIDE_DIR = f'{BASE}/assets/battle-backgrounds/wide'
STATE = f'{WIDE_DIR}/fixed_state.json'

def build_one(e, dark=False):
    n, T, mid, b = e['n'], e['T'], e['mid'], e['byte']
    use_B = mid is not None
    vram, pal = assemble(mid if use_B else 0, b, use_B)
    if dark:
        pal = dark_pal(pal)
        src_fn = f'look{n:02d}_dark.png'
        out_fn = f'look{n:02d}_dark_wide_284.png'
    else:
        src_fn = e['file']
        out_fn = e['file'][:-4] + '_wide_284.png'
    grid = parse_grid(ground_of(T))
    seed = 7919 * n + 131 * T + (b or 0) + (mid or 0)
    ext = extend_grid(grid, random.Random(seed))
    img = render_wide(ext, vram, pal)
    src = Image.open(f'{LOOKS_DIR}/{src_fn}').convert('RGB')
    centre = img.crop((22, 0, 262, 160))
    diff = sum(1 for x in range(240) for y in range(160)
               if centre.getpixel((x, y)) != src.getpixel((x, y)))
    orig_tiles = {c & 0x3FF for row in grid for c in row}
    margin = [ext[r][c] for r in range(32) for c in (0, 1, 2, 35, 36, 37)]
    inset = sum(1 for c in margin if (c & 0x3FF) in orig_tiles)
    inset_pct = round(100.0 * inset / len(margin), 2)
    ok = diff == 0 and inset_pct == 100.0
    return dict(n=n, dark=dark, src=src_fn, file=out_fn, centre_diff=diff,
                inset_pct=inset_pct,
                status='DONE' if ok else 'NEEDS-REVIEW'), img

def main():
    manifest = json.load(open(f'{LOOKS_DIR}/manifest.json'))
    results = []
    imgs = {}
    for e in manifest:
        r, img = build_one(e, dark=False)
        imgs[r['file']] = img
        results.append(r)
        print(f"bright look {e['n']:3d}: centre {r['centre_diff']} px, "
              f"in-set {r['inset_pct']}% -> {r['status']}", flush=True)
    random_looks = [e for e in manifest if e['n_pairs'] > 0]
    assert len(random_looks) == 85
    for e in random_looks:
        r, img = build_one(e, dark=True)
        imgs[r['file']] = img
        results.append(r)
        print(f"dark   look {e['n']:3d}: centre {r['centre_diff']} px, "
              f"in-set {r['inset_pct']}% -> {r['status']}", flush=True)
    bad = [r for r in results if r['status'] != 'DONE']
    if bad:
        print('\nGATE FAILURES — nothing written:')
        for r in bad:
            print('  ', r)
        sys.exit(1)
    for fn, img in imgs.items():
        img.save(f'{WIDE_DIR}/{fn}')
    print(f'\nAll gates pass; wrote {len(imgs)} wide maps.')
    # ---- determinism spot-check: rebuild 1, 39 bright + 23 dark ----
    man = {e['n']: e for e in manifest}
    checks = []
    for n, dark in ((1, False), (39, False), (23, True)):
        r, img = build_one(man[n], dark=dark)
        disk = open(f"{WIDE_DIR}/{r['file']}", 'rb').read()
        same = hashlib.sha256(img.tobytes()).hexdigest() == \
            hashlib.sha256(Image.open(f"{WIDE_DIR}/{r['file']}").convert('RGB')
                           .tobytes()).hexdigest() and \
            len(disk) > 0 and img.size == (284, 160)
        # byte-level: re-encode deterministically via PNG save to buffer
        import io
        buf = io.BytesIO(); img.save(buf, format='PNG')
        byte_same = buf.getvalue() == disk
        checks.append(dict(look=n, dark=dark, file=r['file'],
                           pixel_identical=bool(same), byte_identical=byte_same))
        print(f"determinism look {n} dark={dark}: pixel-identical={same}, "
              f"PNG-byte-identical={byte_same}")
    json.dump(dict(results=results, determinism=checks),
              open(STATE, 'w'), indent=1)
    print(f'state written to {STATE}')

if __name__ == '__main__':
    main()
