#!/usr/bin/env python3
"""Trace #6 census: decode every descriptor's uniform-zone grounds.

For each of the 9 descriptors in the table at 0x080F9244, and each
zone type z defined in its ptrA cell space (z*64 < N_A), decode the
ground a battle produces deep inside that zone type (main-record
build over a single-zone grid, ROM-only planes/streams). Report
distinct grounds per descriptor and game-wide, descriptor sharing,
and ptrC usage. Optionally render each distinct ground (visible
240x160 window, scroll (264,0)) with the starting scene's tileset.
"""
import hashlib
import json
import os
import struct
import sys

sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace6')
import decode_map as dm

OUTDIR = dm.OUTDIR
PROOF = '/home/hatch/workspace/bof-drive-assessment/tools/trace3/entryproof'


def render_ground_png(ground, path):
    """Render the visible battle window from a 2048-byte BG2 map with
    the starting scene's tiles (entryproof VRAM charbase 0x4000) and
    palette. Structural preview for non-starting descriptors."""
    from PIL import Image
    vram = open(f'{PROOF}/vram.bin', 'rb').read()
    pal = open(f'{PROOF}/pal.bin', 'rb').read()

    def rgb15(v):
        r, g, b = v & 31, (v >> 5) & 31, (v >> 10) & 31
        return ((r << 3) | (r >> 2), (g << 3) | (g >> 2), (b << 3) | (b >> 2))

    img = Image.new('RGB', (240, 160))
    px = img.load()
    for sy in range(160):
        my = sy % 256
        for sx in range(240):
            mx = (sx + 264) % 256
            cell = struct.unpack_from('<H', ground, (my // 8) * 64 + (mx // 8) * 2)[0]
            tile, tx, ty = cell & 0x3FF, mx % 8, my % 8
            if (cell >> 10) & 1:
                tx = 7 - tx
            if (cell >> 11) & 1:
                ty = 7 - ty
            pix = vram[0x4000 + tile * 32 + ty * 4 + (tx // 2)]
            nib = (pix >> 4) if tx % 2 else (pix & 0xF)
            bank = (cell >> 12) & 0xF
            cv = struct.unpack_from('<H', pal, bank * 32 + nib * 2)[0]
            px[sx, sy] = rgb15(cv) if nib else rgb15(struct.unpack_from('<H', pal, 0)[0])
    img.save(path)


def run(render=False):
    os.makedirs(OUTDIR, exist_ok=True)
    report = {'descriptors': {}, 'distinct_grounds': {}}
    ground_owner = {}   # hash -> (desc, zone, ground_bytes)
    for d in range(dm.N_DESCRIPTORS):
        ptrA, ptrB, ptrC, ptrD = dm.load_descriptor(d)
        _, n_a = dm.expand_attr_planes(ptrA)
        zones = [z for z in range(256) if z * 64 < n_a]
        per = {}
        ptrc_used = set()
        for z in zones:
            ground, w = _ground_with_usage(d, z, ptrc_used)
            h = hashlib.sha1(ground).hexdigest()[:12]
            per.setdefault(h, []).append(z)
            if h not in ground_owner:
                ground_owner[h] = (d, z, ground)
        # ptrC span: ptrD immediately follows ptrC in every record
        span = ptrD - ptrC
        report['descriptors'][d] = {
            'ptrA': hex(ptrA), 'ptrB': hex(ptrB), 'ptrC': hex(ptrC), 'ptrD': hex(ptrD),
            'N_A': n_a, 'zone_types': len(zones),
            'distinct_grounds': len(per),
            'grounds': {h: zs for h, zs in per.items()},
            'ptrC_span_bytes': span,
            'ptrC_bytes_touched': len(ptrc_used),
            'ptrC_metatiles_used': len({o // 8 for o in ptrc_used}),
        }
        print(f'descriptor {d}: N_A={n_a} zone types={len(zones)} '
              f'distinct grounds={len(per)} ptrC span={span}B touched={len(ptrc_used)}B '
              f'metatiles={len({o // 8 for o in ptrc_used})}', flush=True)
    for h, (d, z, ground) in ground_owner.items():
        report['distinct_grounds'][h] = {'first_desc': d, 'first_zone': z}
        if render:
            render_ground_png(ground, f'{OUTDIR}/ground_{h}_desc{d}_zone{z}.png')
    # sharing: grounds appearing in >1 descriptor
    from collections import defaultdict
    by_hash = defaultdict(list)
    for d, info in report['descriptors'].items():
        for h in info['grounds']:
            by_hash[h].append(d)
    shared = {h: ds for h, ds in by_hash.items() if len(ds) > 1}
    report['shared_grounds'] = shared
    print(f'\nTOTAL distinct grounds (uniform-zone): {len(ground_owner)}')
    print(f'grounds shared by >1 descriptor: {len(shared)}')
    for h, ds in shared.items():
        print(f'  {h}: descriptors {ds}')
    json.dump(report, open(f'{OUTDIR}/census.json', 'w'), indent=1)
    print(f'wrote {OUTDIR}/census.json')


def _ground_with_usage(d, z, ptrc_sink):
    ground, w = dm.uniform_zone_ground(d, z)
    if w.ptrc_offs:
        ptrc_sink |= w.ptrc_offs
    return ground, w


if __name__ == '__main__':
    run(render='--render' in sys.argv)
