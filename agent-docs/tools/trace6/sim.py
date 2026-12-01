#!/usr/bin/env python3
"""Trace #6 simulator: transliteration of the BoF GBA scene map builder.

Functions (USA ROM):
  builder   0x080294A8  - 32-row build driver + prelude
  fn_29344  0x08029344  - dest offset + quadrant state from (x, y)
  fn_29444  0x08029444  - zone index from (x, y) via the zone grid
  fn_29658  0x08029658  - segment emitter (mode 0)
  fn_29730  0x08029730  - the coded-stream cell walk (entry append 0x08029850)
  fn_2A860  0x0802A860  - segment advancer
  converter 0x0802A02C  - packed -> GBA entry conversion (trace #5 formula)

State is supplied externally (EWRAM image / planes / zone grid / records)
so the same code validates against rig captures and runs ROM-only.
"""
import struct

ROM = open('/home/hatch/workspace/bof-drive-assessment/roms/bof1_improved_usa.gba', 'rb').read()

def rom_u8(a):  return ROM[a - 0x08000000]
def rom_u16(a): return struct.unpack_from('<H', ROM, a - 0x08000000)[0]

T97C8 = [struct.unpack_from('<b', ROM, 0x080F97C8 - 0x08000000 + i)[0] for i in range(8)]
T97CC = [struct.unpack_from('<b', ROM, 0x080F97CC - 0x08000000 + i)[0] for i in range(8)]
MASKS_A = ROM[0x080A62C4 - 0x08000000:0x080A62C4 - 0x08000000 + 8]   # expander masks, MSB first
MASKS_B = ROM[0x080A6354 - 0x08000000:0x080A6354 - 0x08000000 + 8]   # 29F9C masks, LSB first

def s8(v):  return v - 256 if v >= 128 else v
def u16(v): return v & 0xFFFF

class Rec:
    """A builder record (0x60 bytes of u16 fields + ROM pointers)."""
    def __init__(self):
        self.f = [0] * 0x30          # u16 fields by byte offset // 2
        self.ptrA = self.ptrB = self.ptrC = self.ptrD = 0
    def g(self, off):     return self.f[off // 2]
    def s(self, off, v):  self.f[off // 2] = v & 0xFFFF
    def x(self): return self.g(0x02)
    def y(self): return self.g(0x06)

class World:
    """Everything the builder reads that is not in the record."""
    def __init__(self, ewram=None):
        self.ewram = ewram            # bytearray 0x40000 or None (planes then from dict)
        self.planes = {}              # addr -> bytes, used when ewram is None
        self.zone_grid = None         # bytes at 0x0202B1C0
        self.stream = bytearray(0x4000)
        self.cursor = 1               # u16 units, [0x03004194]
        self.pending = 0              # stream[0]
        self.flag40EC = 1
        self.subrec0 = 0              # scene record +0xA0 u16 (per-map flags & 7)
        self.map_id = 0
        self.flag2508 = 0             # [0x03002508]
        self.seedA4 = 35              # [0x030041A4]
        self.addend418C = 0           # [0x0300418C]
        self.cell_counter = 0         # [0x0300478C]
        self.ptrc_offs = None         # set() to track ptrC byte offsets read
        self.idx_range = [1 << 30, -1]

    # ---- memory helpers
    def plane_byte(self, addr, idx):
        if self.ewram is not None:
            return self.ewram[(addr - 0x02000000) + idx]
        return self.planes[addr][idx]
    def stream_u16(self, i, v=None):
        if v is None:
            return struct.unpack_from('<H', self.stream, i * 2)[0]
        struct.pack_into('<H', self.stream, i * 2, v & 0xFFFF)
    def append(self, v):
        self.stream_u16(self.cursor, v)
        self.cursor = (self.cursor + 1) & 0xFFFF

    # ---- 0x08029344
    def fn_29344(self, rec):
        x, y = rec.x(), rec.y()
        r3 = (x & 0xFF) >> 2
        rec.s(0x42, r3)
        r4 = ((y & 0xFF) & 0xF8) << 3
        rec.s(0x40, r4)
        ret = ((x & 0x100) << 3) + r3 + r4
        rec.s(0x34, (((x & 8) >> 2) | ((y & 8) >> 1)) & 0xFFFF)
        rec.s(0x36, (((x & 0x10) >> 4) | ((y & 0x10) >> 3)) & 0xFFFF)
        return ret & 0xFFFF

    # ---- 0x08029444
    def fn_29444(self, rec):
        x, y = rec.x(), rec.y()
        a = (x & 0x1F00) >> 8
        b = (y & 0xFF00) >> 3
        rec.s(0x3A, a + b)
        zb = self.zone_grid[a + b]
        sx = (x & 0xE0) >> 5
        rec.s(0x30, sx)
        sy = (y & 0xE0) >> 2
        rec.s(0x32, sy)
        return (zb << 6) + sx + sy & 0xFFFF if False else ((zb << 6) + sx + sy) & 0xFFFF

    # ---- 0x0802A860
    def fn_2A860(self, destofs_box, rec):
        zi = rec.g(0x3A)
        zi = (zi & 0xFFE0) | ((zi + 1) & 31)
        rec.s(0x3A, zi)
        ret = ((self.zone_grid[zi] << 6) + rec.g(0x32)) & 0xFFFF
        d = destofs_box[0]
        destofs_box[0] = (((d & 0xF800) ^ 0x800) | rec.g(0x40)) & 0xFFFF
        return ret

    # ---- 0x08029730 (mode = 5th arg; cntA/cntB are [value] byte cells)
    # Label-faithful: LOOP_HEAD 0x8029750 / RECOMPUTE 0x80297a2+0x80297c8 /
    # INNER 0x80297ea. Returns s8(cntA).
    def fn_29730b(self, idx, cntA, cntB, rec, mode):
        idx &= 0xFFFF
        while True:                                     # LOOP_HEAD
            if s8(cntB[0]) < 0:
                return s8(cntA[0])
            e3 = self.plane_byte(0x02000810, idx)
            if self.subrec0 == 4 or self.flag40EC != 0:
                e3 = 0
            hi = self.plane_byte(0x0200D280, idx) | self.plane_byte(0x020131B0, idx) | e3
            hdr = ((hi << 8) | (rom_u8(rec.ptrA + idx) << 2)) & 0xFFFFFFFF
            to_head = False
            while not to_head:                          # RECOMPUTE
                if s8(cntB[0]) < 0:
                    return s8(cntA[0])
                r4 = (hdr + rec.g(0x36)) & 0xFFFF
                v = (self.plane_byte(0x020171B0, r4) << 8) | rom_u8(rec.ptrB + r4)
                sp12 = (v & 0x1FFF) << 3
                if ((self.subrec0 - 2) & 0xFFFF) <= 1 and sp12 == 8:
                    raise RuntimeError('fn_38DD0 special case triggered (unimplemented)')
                while True:                             # INNER
                    if s8(cntB[0]) < 0:
                        return s8(cntA[0])
                    off = (sp12 + rec.g(0x34)) & 0xFFFF
                    if self.ptrc_offs is not None:
                        self.ptrc_offs.add(off)
                    self.append(rom_u16(rec.ptrC + off))
                    self.cell_counter += 1
                    lo, hi2 = self.idx_range
                    self.idx_range = [min(lo, idx), max(hi2, idx)]
                    d1 = T97C8[mode]
                    rec.s(0x34, rec.g(0x34) ^ (d1 & 0xFFFF))
                    cntA[0] = (cntA[0] - 1) & 0xFF
                    cntB[0] = (cntB[0] - 1) & 0xFF
                    if rec.g(0x34) & (d1 & 0xFFFF):
                        continue                        # INNER again
                    d2 = T97C8[mode + 1]
                    rec.s(0x36, rec.g(0x36) ^ (d2 & 0xFFFF))
                    if rec.g(0x36) & (d2 & 0xFFFF):
                        break                           # -> RECOMPUTE
                    idx = (idx + T97CC[mode]) & 0xFFFF
                    if s8(cntA[0]) < 0:
                        return s8(cntA[0])
                    to_head = True
                    break                               # -> LOOP_HEAD
        return s8(cntA[0])

    # ---- 0x08029658 (mode 0)
    def fn_29658(self, destofs, zoneidx, rec):
        cntA = [self.seedA4 & 0xFF]
        cntB = [((~rec.x()) & 0xF8) >> 3]
        dbox = [destofs & 0xFFFF]
        while True:
            cntB0 = cntB[0]
            self.append(0x80)
            size_slot = self.cursor
            self.append(0)
            self.append(rec.g(0x38) + dbox[0])
            ret = self.fn_29730b(zoneidx, cntA, cntB, rec, 0)
            cntA[0] = ret & 0xFF
            self.stream_u16(size_slot, 2 * s8(cntB0) + 2)
            self.pending = (self.pending + 1) & 0xFFFF
            self.stream_u16(0, self.pending)
            v = s8(cntA[0])
            if v > 31:
                v = 31
            cntB[0] = v & 0xFF
            zoneidx = self.fn_2A860(dbox, rec)
            if s8(cntA[0]) < 0:
                break
        return

    # ---- 0x080294A8
    def builder(self, rec):
        saved = (rec.g(0x00), rec.g(0x02), rec.g(0x04), rec.g(0x06))
        base38 = rec.g(0x38)
        adjust = None
        if self.flag2508 == 0:
            if base38 != 0x1000:
                adjust = 'sub16'
            elif self.subrec0 in (0, 3):
                adjust = 'mask' if base38 == 0x1000 else None
            else:
                adjust = 'sub16'
        else:
            if base38 == 0x1000:
                adjust = 'sub16'
            elif self.subrec0 in (0, 3):
                adjust = 'mask' if base38 == 0x2000 else None
            else:
                adjust = None
        if adjust == 'sub16':
            rec.s(0x02, rec.x() - 16)
            rec.s(0x06, rec.y() - 16)
        elif adjust == 'mask':
            rec.s(0x02, rec.x() & 0xFF00)
            rec.s(0x06, rec.y() & 0xFF00)
        self.cursor = (self.cursor + 1) & 0xFFFF   # 0x8029532: cursor++
        for _ in range(32):
            destofs = self.fn_29344(rec)
            zoneidx = self.fn_29444(rec)
            self.fn_29658(destofs, zoneidx, rec)
            rec.s(0x06, rec.y() + 8)
        rec.s(0x00, saved[0]); rec.s(0x02, saved[1])
        rec.s(0x04, saved[2]); rec.s(0x06, saved[3])

    # ---- 0x0802A02C converter (trace #5 formula)
    def converter(self):
        pos = 1  # u16 units; first command header at index 1
        n = self.pending
        for _ in range(n):
            mode = self.stream_u16(pos)
            size = self.stream_u16(pos + 1)
            for i in range(size // 2):
                raw = self.stream_u16(pos + 3 + i)
                out = (raw & 0x3FF) | ((((raw >> 10) & 7) + self.addend418C) << 12) | ((raw >> 4) & 0xC00)
                self.stream_u16(pos + 3 + i, out)
            pos += 3 + size // 2
        return pos
