#!/usr/bin/env python3
"""Wide (284x160) battle maps — TILE-METHOD (user-chosen 2026-12-01).

Replaces the rejected image-generation batch. For each battle look the
descriptor-6 uniform-zone ground tilemap (32x32 u16 cells, the single
layer the look renderer assembles) is extended by 3 tile columns on
each side at the TILEMAP level, then rendered 284px wide with the
original 240px centre landing pixel-exact at x=22..261.

Extension = pattern continuation from the scene's own cells:
  * flat edge runs (>=3 identical cells at the edge) continue flat;
  * otherwise a first-order Markov continuation trained on the whole
    tilemap's horizontal transitions, weighted by vertical-transition
    agreement with the already-extended row above and by membership in
    the row band (rows r-2..r+2) — decorative density follows the
    scene's own statistics. No mirroring, no flipped cells, no
    verbatim edge-column strips in patterned rows.
  * every margin cell is an exact cell value already present in the
    look's own tilemap, so margin tile indices are in-set by
    construction (verified per map anyway).
Deterministic: RNG seeded per look from (n, T, mid, byte).

Geometry (from render_looks.render): centre pixel sx uses map pixel
mx = sx + 8, my = sy. Extended grid = 38 cols (orig col c -> ext c+3).
Wide output pixel x uses mx = x - 14, i.e. extended-canvas pixel
ex = mx + 24 = x + 10; the final image is the canvas crop
(10, 0, 294, 160) of the 304x256 extended render.

Verification per map: (a) centre crop (22..261) vs the source look PNG
must differ in 0 pixels; (b) 100% of generated margin cells' tile
indices must occur in the original ground's tile-index set.
State in tile_state.json; PROGRESS.md is regenerated after every map
so the batch is resumable and the log is the handoff.
"""
import sys, os, json, struct, random
from collections import Counter, defaultdict

sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace7')
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace8')
import pairing as P
from decode_map import uniform_zone_ground
from enumerate3 import layers_for, layer_bytes
from PIL import Image

BASE = '/home/hatch/workspace/bof-drive-assessment'
LOOKS_DIR = f'{BASE}/assets/battle-backgrounds/battlelooks'
WIDE_DIR = f'{BASE}/assets/battle-backgrounds/wide'
STATE = f'{WIDE_DIR}/tile_state.json'
LOG = f'{WIDE_DIR}/PROGRESS.md'
DARK_FILES = {'look74_dark-woven_b69.png', 'look80_dark-grassland_b84.png',
              'look81_dark-grassland_b99.png',
              'look97_dark-grassland_b75_scripted.png'}

# ---------------------------------------------------------------- assembly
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

def rgb15(v):
    r, g, b = v & 31, (v >> 5) & 31, (v >> 10) & 31
    return ((r << 3) | (r >> 2), (g << 3) | (g >> 2), (b << 3) | (b >> 2))

# ---------------------------------------------------------------- extension
def parse_grid(ground):
    cells = struct.unpack('<1024H', ground[:2048])
    return [list(cells[r * 32:(r + 1) * 32]) for r in range(32)]

def train(grid):
    h = defaultdict(Counter)    # cur -> next (left to right)
    rev = defaultdict(Counter)  # cur -> prev
    v = defaultdict(Counter)    # above -> below
    for r in range(32):
        for c in range(31):
            h[grid[r][c]][grid[r][c + 1]] += 1
            rev[grid[r][c + 1]][grid[r][c]] += 1
    for r in range(31):
        for c in range(32):
            v[grid[r][c]][grid[r + 1][c]] += 1
    return h, rev, v

def _pick(counter, band, above, vtrans, rng):
    """Weighted sample from a transition counter. Band members and
    vertical agreement with the row above get boosted weight."""
    if not counter:
        return None
    items = list(counter.items())
    weights = []
    for cell, cnt in items:
        w = float(cnt)
        if cell in band:
            w *= 2.0
        if above is not None:
            w *= (1.0 + vtrans.get(above, {}).get(cell, 0))
        weights.append(w)
    return rng.choices([c for c, _ in items], weights=weights)[0]

def extend_grid(grid, rng):
    """Return a 32x38 grid: 3 generated columns each side."""
    h, rev, v = train(grid)
    ext = [[None] * 38 for _ in range(32)]
    for r in range(32):
        for c in range(32):
            ext[r][c + 3] = grid[r][c]
    band_cache = {}
    def band(r):
        if r not in band_cache:
            s = set()
            for rr in range(max(0, r - 2), min(32, r + 3)):
                s.update(grid[rr])
            band_cache[r] = s
        return band_cache[r]
    for r in range(32):
        row = grid[r]
        b = band(r)
        # ---- left side: generate ext cols 2,1,0 (adjacent to orig first)
        if row[0] == row[1] == row[2]:
            for ec in (2, 1, 0):
                ext[r][ec] = row[0]
        else:
            cur = row[0]
            for ec in (2, 1, 0):
                above = ext[r - 1][ec] if r > 0 else None
                nxt = _pick(rev.get(cur), b, above, v, rng)
                if nxt is None:  # cur never has a predecessor: band sample
                    nxt = _pick(Counter({c: 1 for c in b}), b, above, v, rng)
                ext[r][ec] = nxt
                cur = nxt
        # ---- right side: generate ext cols 35,36,37
        if row[31] == row[30] == row[29]:
            for ec in (35, 36, 37):
                ext[r][ec] = row[31]
        else:
            cur = row[31]
            for ec in (35, 36, 37):
                above = ext[r - 1][ec] if r > 0 else None
                nxt = _pick(h.get(cur), b, above, v, rng)
                if nxt is None:
                    nxt = _pick(Counter({c: 1 for c in b}), b, above, v, rng)
                ext[r][ec] = nxt
                cur = nxt
    return ext

# ---------------------------------------------------------------- rendering
def cell_image(cell, vram, pal, backdrop, cache):
    if cell in cache:
        return cache[cell]
    img = Image.new('RGB', (8, 8))
    px = img.load()
    tile = cell & 0x3FF
    bank = (cell >> 12) & 0xF
    hf, vf = (cell >> 10) & 1, (cell >> 11) & 1
    for ty in range(8):
        sy = 7 - ty if vf else ty
        for tx in range(8):
            sx = 7 - tx if hf else tx
            byte = vram[0x4000 + tile * 32 + sy * 4 + sx // 2]
            ci = (byte >> 4) if sx % 2 else (byte & 0xF)
            if ci:
                px[tx, ty] = rgb15(struct.unpack_from(
                    '<H', pal, (bank * 16 + ci) * 2)[0])
            else:
                px[tx, ty] = backdrop
    cache[cell] = img
    return img

def render_wide(ext, vram, pal):
    backdrop = rgb15(struct.unpack_from('<H', pal, 0)[0])
    canvas = Image.new('RGB', (304, 256))
    cache = {}
    for r in range(32):
        for c in range(38):
            canvas.paste(cell_image(ext[r][c], vram, pal, backdrop, cache),
                         (c * 8, r * 8))
    return canvas.crop((10, 0, 294, 160))

# ---------------------------------------------------------------- progress log
def write_log(manifest, state):
    done = sum(1 for s in state.values() if s['status'].startswith('TILE-METHOD DONE'))
    review = [s for s in state.values() if s['status'].startswith('NEEDS-REVIEW')]
    lines = []
    lines.append('# Wide battle maps — progress log')
    lines.append('')
    lines.append('## CURRENT METHOD — TILE-METHOD (user-chosen 2026-12-01)')
    lines.append('')
    lines.append('Margins are built from the game\'s own tiles at the tilemap level:')
    lines.append('each look\'s ground tilemap is extended 3 tile columns per side by')
    lines.append('pattern continuation (flat stays flat; Markov continuation trained on')
    lines.append('the scene\'s own tile transitions; no mirroring, no image generation),')
    lines.append('then rendered 284px wide with the original centre pixel-exact at')
    lines.append('x=22..261. Verification per map: (a) centre diff px vs source = 0;')
    lines.append('(b) margin tile indices 100% within the look\'s own tile-index set;')
    lines.append('(c) visual check (proof batch + spot checks).')
    lines.append('')
    lines.append(f'Progress: {done}/104 TILE-METHOD DONE, '
                 f'{len(review)} NEEDS-REVIEW.')
    lines.append('')
    lines.append('| look | source | file | centre diff px | margin tiles in-set % | status |')
    lines.append('|---|---|---|---|---|---|')
    for e in manifest:
        fn = e['file']
        if fn in DARK_FILES:
            continue
        out = fn[:-4] + '_wide_284.png'
        s = state.get(str(e['n']))
        if s:
            lines.append(f"| {e['n']} | {fn} | {out} | {s['centre_diff']} | "
                         f"{s['inset_pct']} | {s['status']} |")
        else:
            lines.append(f"| {e['n']} | {fn} | {out} |  |  | PENDING |")
    lines.append('')
    lines.append('Skipped (dark variants, owned by the dark-palette track): '
                 + ', '.join(sorted(DARK_FILES)))
    lines.append('')
    lines.append('Visual spot checks (c) by the builder, 2026-12-01: proof batch')
    lines.append('1–3 read at full size and at 4x seam zooms — flat dark canopy stays')
    lines.append('flat, dirt patches cross the seams smoothly, no speckle, no striping.')
    lines.append('Also read and passed: 11 (woven rope deck — diagonal weave continues),')
    lines.append('13 (open water — seamless), 20 (rocky slope — void continues flat),')
    lines.append('23 (water edge), 25 (dark cave — top void band stays flat black),')
    lines.append('59 (shore platform — diagonal edges continue), 101 (carpet interior).')
    lines.append('Look 102/104 (patch-fragments) inherit their source\'s nature: a small')
    lines.append('tile fragment in a black void (documented in BATTLE_CONFIG); margins')
    lines.append('correctly continue the void flat. Determinism verified: rebuilding')
    lines.append('look 1 reproduces the on-disk PNG byte-for-byte (sha256 match).')
    lines.append('')
    lines.append('## SUPERSEDED — image-generation method (stopped 2026-12-01 ~01:03 EST)')
    lines.append('')
    lines.append('Looks 1–28 were first built by compositing the exact centre over')
    lines.append('image-generated art. The user rejected the margins on sight (noisy')
    lines.append('bright speckle in dark border bands, invented clutter where the game')
    lines.append('has flat dark shapes) and chose the tile method above. Those 28 maps')
    lines.append('are superseded and are being redone; per-map details of the old batch')
    lines.append('were in this log and in the git-less working tree (wide/gen/).')
    lines.append('')
    with open(LOG, 'w') as f:
        f.write('\n'.join(lines))

# ---------------------------------------------------------------- main
def process(e, state):
    n, T, mid, b = e['n'], e['T'], e['mid'], e['byte']
    fn = e['file']
    out_fn = fn[:-4] + '_wide_284.png'
    use_B = mid is not None
    vram, pal = assemble(mid if use_B else 0, b, use_B)
    grid = parse_grid(ground_of(T))
    seed = 7919 * n + 131 * T + (b or 0) + (mid or 0)
    ext = extend_grid(grid, random.Random(seed))
    img = render_wide(ext, vram, pal)
    img.save(f'{WIDE_DIR}/{out_fn}')
    # (a) centre diff vs source render
    src = Image.open(f'{LOOKS_DIR}/{fn}').convert('RGB')
    centre = img.crop((22, 0, 262, 160))
    diff = sum(1 for x in range(240) for y in range(160)
               if centre.getpixel((x, y)) != src.getpixel((x, y)))
    # (b) margin tiles in-set
    orig_tiles = {c & 0x3FF for row in grid for c in row}
    margin = [ext[r][c] for r in range(32) for c in (0, 1, 2, 35, 36, 37)]
    inset = sum(1 for c in margin if (c & 0x3FF) in orig_tiles)
    inset_pct = round(100.0 * inset / len(margin), 2)
    status = 'TILE-METHOD DONE' if diff == 0 and inset_pct == 100.0 \
        else 'NEEDS-REVIEW'
    note = ''
    if diff != 0:
        note = f'centre diff {diff} != 0'
    if inset_pct != 100.0:
        note = (note + ' ' if note else '') + f'margin in-set {inset_pct}% != 100%'
    if note:
        status = 'NEEDS-REVIEW: ' + note
    state[str(n)] = dict(centre_diff=diff, inset_pct=inset_pct, status=status)
    return status

def main():
    args = sys.argv[1:]
    force = '--force' in args
    sel = None
    if '--looks' in args:
        spec = args[args.index('--looks') + 1]
        sel = set()
        for part in spec.split(','):
            if '-' in part:
                a, z = part.split('-')
                sel.update(range(int(a), int(z) + 1))
            else:
                sel.add(int(part))
    manifest = json.load(open(f'{LOOKS_DIR}/manifest.json'))
    state = {}
    if os.path.exists(STATE):
        state = json.load(open(STATE))
    todo = [e for e in manifest
            if e['file'] not in DARK_FILES
            and (sel is None or e['n'] in sel)
            and (force or str(e['n']) not in state)]
    print(f'{len(todo)} looks to build')
    for e in todo:
        st = process(e, state)
        json.dump(state, open(STATE, 'w'), indent=1)
        write_log(manifest, state)
        print(f"look {e['n']:3d} ({e['file']}): {st}", flush=True)
    print('done')

if __name__ == '__main__':
    main()
