#!/usr/bin/env python3
"""Decode a Breath of Fire (GBA) scene's battle ground from the ROM alone.

Trace #6 (2026-12-01) cracked the coded map stream's grammar: the
scene builder 0x080294A8 and its cell walk 0x08029730 read a
descriptor's ptrA/ptrB/ptrC streams (descriptor table 0x080F9244)
plus attribute planes expanded into EWRAM from ptrA (0x08028400) and
ptrB (0x08029F9C). This script replicates the whole chain in Python:

  descriptor -> planes (ROM) -> builder simulation (caller A path:
  main record + record+0x50, converter 0x0802A02C) -> upload stream
  -> drainer replay (decode_ground.replay) -> BG2 ground tilemap.

Validation (descriptor 6, the starting scene): the produced stream
matches the rig's at-flip capture byte-exact over all 5,570 bytes
(160/160 commands; the only differing byte is stream[0], the pending
count, which the drainer had already reset to 0 in the capture),
and the replayed BG2 ground matches the real one 0/2,048 bytes.

The one input that is NOT from the ROM file: the per-map zone grid
(EWRAM 0x0202B1C0) and the battle position. For descriptor 6 those
come from the trace-6 rig capture of the starting scene
(tools/trace6/cap/zone_grid.bin; position from the camera globals).
The zone grid's ROM loader is still unpinned (see trace #6 notes);
everything else — planes, streams, walk — is ROM-only.

Usage:
  decode_map.py 6 [--out prefix]     anchored decode + validation
  decode_map.py --census [--render] census over all descriptors:
                                     uniform-zone grounds per zone
                                     type, distinct-ground counts.
"""
import struct
import sys

sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools/trace6')
from sim import World, Rec, ROM, MASKS_A  # noqa: E402
from decode_ground import replay          # noqa: E402

DESC_TABLE = 0x080F9244
N_DESCRIPTORS = 9
CAP = '/home/hatch/workspace/bof-drive-assessment/tools/trace6/cap'
OUTDIR = '/home/hatch/workspace/bof-drive-assessment/assets/battle-backgrounds/decoded'


def s8(v):
    return v - 256 if v >= 128 else v


def load_descriptor(i, rom=ROM):
    o = DESC_TABLE - 0x08000000 + i * 16
    a, b, c, d = struct.unpack_from('<IIII', rom, o)
    return a, b, c, d


def expand_attr_planes(ptrA, rom=ROM):
    """0x08028400 net effect: ptrA bit-planes -> EWRAM byte planes.

    ptrA layout: u16 N (cell count), N bytes of per-cell data, then
    3 bit-planes of N bits each. Plane k becomes bytes of value
    4<<k at 0x0200D280 / 0x020131B0 / 0x02000810 (bit order MSB first).
    """
    N = struct.unpack_from('<H', rom, ptrA - 0x08000000)[0]
    planes = {}
    for k, base in enumerate((0x0200D280, 0x020131B0, 0x02000810)):
        # the game DMA-clears 0x2000 bytes per plane; descriptors with
        # N > 0x2000 write/read beyond that in EWRAM. Bit-SET cells are
        # exact at any index; unset cells beyond 0x2000 read as 0 here
        # (in-game: uncleared EWRAM) -- census caveat, see trace #6.
        pl = bytearray(max(N, 0x2000))
        src = ptrA + 2 + N + (N >> 3) * k - 0x08000000
        for p in range(N):
            if rom[src + (p >> 3)] & MASKS_A[p & 7]:
                pl[p] = 4 << k
        planes[base] = bytes(pl)
    return planes, N


def expand_171_plane(ptrB, rom=ROM):
    """0x08029F9C: ptrB's two bit-planes -> 2-bit byte plane 0x020171B0.

    ptrB layout: u16 H (entry count = H<<2 bytes follow), H<<2 bytes
    of index low-bytes, then two bit-planes of H<<2 bits each (low
    plane first). Output byte j = 2*hi_bit + lo_bit.
    """
    H = struct.unpack_from('<H', rom, ptrB - 0x08000000)[0]
    LEN = H << 2
    lo = ptrB + 2 + LEN - 0x08000000
    hi = lo + (LEN >> 3) + (1 if LEN & 7 else 0)
    pl = bytearray(0x2000)
    for bj in range((LEN + 7) // 8):
        hb = rom[hi + bj]
        lb = rom[lo + bj]
        for k in range(7, -1, -1):
            j = bj * 8 + (7 - k)
            if j < len(pl):
                pl[j] = (((hb >> k) & 1) << 1) | ((lb >> k) & 1)
    return bytes(pl)


def make_rec(ptrA, ptrB, ptrC, ptrD, rom=ROM):
    """A builder record as 0x08028B30 leaves it (descriptor loaded)."""
    r = Rec()
    r.ptrA, r.ptrB, r.ptrC, r.ptrD = ptrA + 2, ptrB + 2, ptrC, ptrD
    r.s(0x2C, struct.unpack_from('<H', rom, ptrA - 0x08000000)[0])
    r.s(0x2E, struct.unpack_from('<H', rom, ptrB - 0x08000000)[0] << 2)
    return r


def caller_a_build(w, main_rec, rec50, gate96=True):
    """The builder half of palette caller A (0x080285CC): build the
    main record, rewind one u16, build record+0x50, convert."""
    w.builder(main_rec)
    if gate96:
        w.cursor = (w.cursor - 1) & 0xFFFF
        w.builder(rec50)
    w.converter()
    return bytes(w.stream[:w.cursor * 2])


def anchored_decode(desc_idx=6, rom=ROM):
    """Descriptor 6 at the starting scene's battle spot (proven path)."""
    ptrA, ptrB, ptrC, ptrD = load_descriptor(desc_idx, rom)
    planes, _ = expand_attr_planes(ptrA, rom)
    planes[0x020171B0] = expand_171_plane(ptrB, rom)
    w = World(ewram=None)
    w.planes = planes
    w.zone_grid = open(f'{CAP}/zone_grid.bin', 'rb').read()
    w.cursor = 0
    w.flag40EC = 1
    w.subrec0 = 0
    w.map_id = 0
    w.flag2508 = 0
    w.seedA4 = 35
    w.addend418C = 0
    main_rec = make_rec(ptrA, ptrB, ptrC, ptrD, rom)
    main_rec.s(0x02, 0x0F00)   # camera-derived position (0x08028980)
    main_rec.s(0x06, 0x2F00)
    main_rec.s(0x38, 0)        # dest base (0x0803C150)
    rec50 = make_rec(ptrA, ptrB, ptrC, ptrD, rom)
    rec50.s(0x38, 0x1000)
    stream = caller_a_build(w, main_rec, rec50)
    ground = bytes(replay(stream)[0x800:0x1000])
    return stream, ground, w


def uniform_zone_ground(desc_idx, zone, rom=ROM):
    """The ground a battle deep inside one zone type produces: a
    main-record build at a zone-aligned origin over a zone grid
    filled with a single zone-type byte."""
    ptrA, ptrB, ptrC, ptrD = load_descriptor(desc_idx, rom)
    planes, _ = expand_attr_planes(ptrA, rom)
    planes[0x020171B0] = expand_171_plane(ptrB, rom)
    w = World(ewram=None)
    w.planes = planes
    w.zone_grid = bytes([zone]) * 0x2000
    w.cursor = 0
    w.flag40EC = 1
    w.subrec0 = 0
    w.map_id = 0
    w.flag2508 = 0
    w.seedA4 = 35
    w.addend418C = 0
    rec = make_rec(ptrA, ptrB, ptrC, ptrD, rom)
    # same anchor as the proven descriptor-6 battle build, so the
    # ground lands in the same VRAM block; the grid being uniform,
    # every zone lookup returns this zone type
    rec.s(0x02, 0x0F00)
    rec.s(0x06, 0x2F00)
    rec.s(0x38, 0)
    w.ptrc_offs = set()
    w.builder(rec)
    w.converter()
    stream = bytes(w.stream[:w.cursor * 2])
    ground = bytes(replay(stream)[0x800:0x1000])
    return ground, w


def main():
    args = sys.argv[1:]
    if '--census' in args:
        import census
        census.run(render='--render' in args)
        return
    idx = int(args[0]) if args else 6
    stream, ground, w = anchored_decode(idx)
    print(f'descriptor {idx}: stream {len(stream)} bytes, '
          f'{w.pending} commands, {w.cell_counter} cells appended')
    ref_stream = open(f'{CAP}/stream.bin', 'rb').read()
    ew = open(f'{CAP}/ewram_full.bin', 'rb').read()
    ref_full = ew[0x5810:0x5810 + len(stream)]
    d = sum(1 for a, b in zip(stream, ref_full) if a != b)
    print(f'stream vs at-flip capture (full EWRAM): {d}/{len(stream)} bytes differ'
          f' (byte 0 = pending count, drained in the capture)')
    from decode_ground import replay as _replay
    ref_ground = bytes(_replay(ref_full)[0x800:0x1000])
    dg = sum(1 for a, b in zip(ground, ref_ground) if a != b)
    print(f'BG2 ground vs real ground: {dg}/2048 bytes differ')
    out = f'{OUTDIR}/desc{idx}_ground.bin'
    import os
    os.makedirs(OUTDIR, exist_ok=True)
    open(out, 'wb').write(ground)
    open(f'{OUTDIR}/desc{idx}_stream.bin', 'wb').write(stream)
    print(f'wrote {out} and desc{idx}_stream.bin')


if __name__ == '__main__':
    main()
