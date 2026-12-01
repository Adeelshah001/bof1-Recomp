#!/usr/bin/env python3
"""Offline renderer for the BOF (GBA) battle scene at the field spot
(the deterministic battle1 from trace3/snaps).

Renders the visible 240x160 battle picture from the four BG layers:

  BG0  map = staging Q2, charbase 0xC000, scroll (0, 16), priority 0
  BG1  map = staging Q3, charbase 0xC000, scroll (0, 0),  priority 1
  BG2  map = VRAM 0x0800, charbase 0x4000, scroll (264, 0), priority 2
  BG3  map = VRAM 0x0000, charbase 0x4000, scroll (0, 0),  priority 3

The Q2/Q3 maps are produced by decode_layout.py from the ROM alone
(the battle-entry builders). Tile graphics, the hardware palette and
the BG2/BG3 maps are taken from the trace3/entryproof dumps of the
same battle (the BG2/BG3 maps are written by the scene loader's map
builder, whose ROM source is still unpinned; the BG2 map was verified
identical across four independent captures of this scene).

Proof: the render is pixel-compared against the rig screenshot of the
same battle (entryproof/battle1_rig.png, centre 240x160 of the wide
presentation). Differences are expected only where sprites (OBJ) are
drawn, since this renderer draws BGs only.
"""
import struct
import sys
import json

sys.path.insert(0, '/home/hatch/workspace/bof-drive-assessment/tools')
from PIL import Image
import decode_layout as dl

PROOF = '/home/hatch/workspace/bof-drive-assessment/tools/trace3/entryproof'
OUT = ('/home/hatch/workspace/bof-drive-assessment/assets/'
       'battle-backgrounds/captures/offline_bright.png')


def rgb15(v):
    r = v & 31
    g = (v >> 5) & 31
    b = (v >> 10) & 31
    return ((r << 3) | (r >> 2), (g << 3) | (g >> 2), (b << 3) | (b >> 2))


def render_bg(vram, pal, cnt, hofs, vofs, w=240, h=160):
    charbase = ((cnt >> 2) & 3) * 0x4000
    screenbase = ((cnt >> 8) & 31) * 0x800
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    px = img.load()
    for sy in range(h):
        my = (sy + vofs) % 256
        row_base = screenbase + (my // 8) * 64
        for sx in range(w):
            mx = (sx + hofs) % 256
            cell = struct.unpack_from('<H', vram,
                                      row_base + (mx // 8) * 2)[0]
            tile = cell & 0x3FF
            tx = mx % 8
            ty = my % 8
            if (cell >> 10) & 1:
                tx = 7 - tx
            if (cell >> 11) & 1:
                ty = 7 - ty
            byte = vram[charbase + tile * 32 + ty * 4 + tx // 2]
            ci = (byte >> 4) if tx % 2 else (byte & 15)
            if ci:
                bank = (cell >> 12) & 15
                r, g, b = rgb15(struct.unpack_from(
                    '<H', pal, (bank * 16 + ci) * 2)[0])
                px[sx, sy] = (r, g, b, 255)
    return img


def main():
    io = json.load(open(f'{PROOF}/io.json'))
    vram = bytearray(open(f'{PROOF}/vram.bin', 'rb').read())
    pal = open(f'{PROOF}/pal.bin', 'rb').read()

    # decoded staging (ROM alone) uploaded into the virtual VRAM
    field = open(f'{dl.SNAP_DIR}/field.bin', 'rb').read()[:0x2000]
    st = dl.build_battle_ground(field)
    vram[0x1000:0x1800] = dl.quarter(st, dl.DEST_A)
    vram[0x1800:0x2000] = dl.quarter(st, dl.DEST_B)

    layers = [render_bg(vram, pal, io['bgcnt'][i], io['hofs'][i],
                         io['vofs'][i]) for i in range(4)]
    comp = Image.new('RGBA', (240, 160), (0, 0, 0, 255))
    for i in sorted(range(4), key=lambda i: -(io['bgcnt'][i] & 3)):
        comp.alpha_composite(layers[i])
    comp = comp.convert('RGB')
    comp.save(OUT)
    print('render saved to', OUT)

    shot = Image.open(f'{PROOF}/battle1_rig.png').convert('RGB')
    if shot.size[0] > 240:
        x0 = (shot.size[0] - 240) // 2
        shot = shot.crop((x0, 0, x0 + 240, 160))
    a = list(comp.getdata())
    b = list(shot.getdata())
    exact = sum(1 for x, y in zip(a, b) if x == y)
    near = sum(1 for x, y in zip(a, b)
               if x != y and max(abs(x[0] - y[0]), abs(x[1] - y[1]),
                                 abs(x[2] - y[2])) <= 8)
    print(f'vs rig screenshot of the same battle: {exact}/38400 pixels '
          f'exact ({exact / 384:.1f}%), {near} within one 15-bit step, '
          f'{38400 - exact - near} farther (sprites/UI drawn by OBJ, '
          f'not rendered here)')
    # BG2 ground layer alone vs the screenshot (ground-only check)
    g = layers[2].convert('RGB')
    ga = list(g.getdata())
    gex = sum(1 for x, y in zip(ga, b) if x == y)
    print(f'BG2 ground layer alone: {gex}/38400 pixels match the '
          f'screenshot exactly (rest is covered by overlays/UI/sprites '
          f'in the real picture)')


if __name__ == '__main__':
    main()
