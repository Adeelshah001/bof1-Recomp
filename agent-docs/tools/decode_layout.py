#!/usr/bin/env python3
"""Offline decoder for the BOF (GBA) battle-ground layout builders.

Replicates, from the USA ROM alone, the writes the battle scene setup
makes into the BG staging quarters Q2 (EWRAM 0x0201AFC0) and Q3
(0x0201B7C0) at battle entry:

  0x0806BA58(sel, col, first_row)  - 4 DMA strip rows (16 cells each)
                                     -> Q3, 4 delta rows -> Q2
  0x0806CB08()                     - two short 0x8000-base strips
                                     -> Q2 rows 2/3, col 12
  0x0806B710(sel, col, first_row)  - 9 DMA strip rows (10 cells each)
                                     -> Q3, 11 delta rows -> Q2

Layout data: the single descriptor at ROM 0x08150C68
  {u32 destA=Q2, u32 widthA=32, u32 destB=Q3, u32 widthB=32},
strip table at 0x08150C78 (u16 entries 0x8041..0x8046 repeating),
delta streams = 0-terminated u16 sequences; a written entry is
(base + delta) & 0xFFFF with base = 0x8000 | (sel<<12) | 0x40 for the
row-band writers and 0x8000 for 0x0806CB08.

Call sequence/args for the field-spot battle (from the setup code at
0x08071FEA / 0x08072056): BA58(0, 7, 1), CB08(), B710(0, 10, 6),
then the patch stamper 0x0806C03C(10, 6) (12 byte-stream stamps via
0x0806BD58) and a palette-A restamp of the row-10 patch.

Validation: start from the field staging dump (trace3/snaps/field.bin,
EWRAM 0x02019FC0 + 0x8000) and compare the resulting Q2/Q3 against
trace3/snaps/battle1_entry.bin. Current result: Q3 byte-exact
(0/1024 cells differ); Q2 differs at 28/1024 cells, all of them the
enemy platform strip (rows 18-21, cols 8-14), whose writer is not
modelled yet (see BATTLE_BUILDER_TRACE.md, trace #4). Usage:

  decode_layout.py [--snap battle1_entry] [--out decoded_staging.bin]
"""
import struct
import sys

ROM_PATH = '/home/hatch/workspace/bof-drive-assessment/roms/bof1_improved_usa.gba'
SNAP_DIR = '/home/hatch/workspace/bof-drive-assessment/tools/trace3/snaps'
STAGE_BASE = 0x02019FC0          # snap files start at this EWRAM address
DESC_ADDR = 0x08150C68
STRIP_ADDR = 0x08150C78

rom = open(ROM_PATH, 'rb').read()


def ru16(addr):
    return struct.unpack_from('<H', rom, addr - 0x08000000)[0]


def ru32(addr):
    return struct.unpack_from('<I', rom, addr - 0x08000000)[0]


DEST_A = ru32(DESC_ADDR)         # 0x0201AFC0 (Q2)
WIDTH_A = ru32(DESC_ADDR + 4)    # 32
DEST_B = ru32(DESC_ADDR + 8)     # 0x0201B7C0 (Q3)
WIDTH_B = ru32(DESC_ADDR + 12)   # 32


class Staging:
    """The 0x2000-byte staging workspace Q0..Q3 (offsets from STAGE_BASE)."""

    def __init__(self, initial=None):
        self.mem = bytearray(initial) if initial is not None else bytearray(0x2000)

    def off(self, addr):
        return addr - STAGE_BASE

    def write16(self, addr, val):
        struct.pack_into('<H', self.mem, self.off(addr), val & 0xFFFF)

    def read16(self, addr):
        return struct.unpack_from('<H', self.mem, self.off(addr))[0]


def delta_stream(addr):
    """Read a 0-terminated u16 delta stream from ROM; return the deltas."""
    out = []
    while True:
        v = ru16(addr)
        if v == 0:
            return out
        out.append(v)
        addr += 2


def dma_strip_phase(st, sel, col, first_row, nrows, count):
    """Phase 1 of the row-band writers: DMA `count` halfwords of the
    strip table into destB for each row first_row..first_row+nrows-1.
    SAD index = ((col mod 6) - (row mod 6)) mod 6 entries. The DMA
    count is per-builder: 0x0806BA58 uses 16 (CNT pool 0x80000010),
    0x0806B710 uses 10 (CNT pool 0x8000000A)."""
    for row in range(first_row, first_row + nrows):
        phase = ((col % 6) - (row % 6)) % 6
        src = STRIP_ADDR + phase * 2
        dst = DEST_B + (WIDTH_B * row + col) * 2
        for i in range(count):
            st.write16(dst + i * 2, ru16(src + i * 2))


def delta_rows(st, sel, col, first_row, streams):
    """Unrolled delta-row blocks of the row-band writers into destA."""
    base = 0x8000 | ((sel & 0xF) << 12) | 0x40
    for i, saddr in enumerate(streams):
        row = first_row + i
        dst = DEST_A + (WIDTH_A * row + col) * 2
        for j, d in enumerate(delta_stream(saddr)):
            st.write16(dst + j * 2, base + d)


def builder_ba58(st, sel, col, first_row):
    """0x0806BA58: 4 strip rows of 16 cells, 4 delta rows."""
    dma_strip_phase(st, sel, col, first_row, 4, 16)
    delta_rows(st, sel, col, first_row,
               [0x08150D18, 0x08150D3A, 0x08150D3A, 0x08150D5C])


def builder_b710(st, sel, col, first_row):
    """0x0806B710: 9 strip rows of 10 cells (loop bound first_row+9),
    11 delta rows."""
    dma_strip_phase(st, sel, col, first_row, 9, 10)
    delta_rows(st, sel, col, first_row,
               [0x08150CC0, 0x08150CD6] + [0x08150CEC] * 8 + [0x08150D02])


def byte_stream(addr):
    """Read a 0-terminated byte stream from ROM (0x0806BD58's data)."""
    out = []
    while True:
        v = rom[addr - 0x08000000]
        if v == 0:
            return out
        out.append(v)
        addr += 1


def bd58(st, sel, col, row, stream_addr):
    """0x0806BD58(sel, col, row, stream): stamp one row of destA from a
    byte stream. Entry = (sel+8)<<12 | 0x840 for bytes <= 31, else
    (sel+8)<<12 | (byte + 0x5E). Stops at a 0 byte (max 64 cells)."""
    base = ((sel + 8) & 0xF) << 12
    dst = DEST_A + (WIDTH_A * row + col) * 2
    for j, b in enumerate(byte_stream(stream_addr)[:64]):
        entry = base | 0x840 if b <= 31 else base | (b + 0x5E)
        st.write16(dst + j * 2, entry)


def builder_cb08(st):
    """0x0806CB08: parts 1-2 are base-0x8000 delta strips into destA
    rows 2/3 at col 12, from streams 0x08150EA4 / 0x08150EBA. Part 3 is
    a BD58 stamp at (col 16, row 2) from stream 0x08150ED0, gated on a
    nonzero u32 at IWRAM 0x03000F48; that flag is CLEAR in the
    field-spot battle (the snap's row 2 col 16 keeps part 1's 0x8166,
    not the stamp's 0x814F), so it is not applied here."""
    for row, saddr in ((2, 0x08150EA4), (3, 0x08150EBA)):
        dst = DEST_A + (WIDTH_A * row + 12) * 2
        for j, d in enumerate(delta_stream(saddr)):
            st.write16(dst + j * 2, 0x8000 + d)


def builder_c03c(st, a, b):
    """0x0806C03C(a, b): the decorative-patch stamper. Called from the
    battle setup as C03C(10, 6) right after B710. With r7=a, r6=b+2,
    it BD58-stamps small tile shapes over the placeholder band at
    columns a+3, a+1 and a+8, rows b+2, b+4, b+6, b+8. The last stamp's
    stream depends on a RAM flag (0x03000F98): 0x08150DAE if set,
    0x08150DAC if clear; both bytes are <= 31, so the written entry is
    0x8840 either way."""
    r7, r6 = a, b + 2
    bd58(st, 0, r7 + 3, r6, 0x08150D8C)       # (13, 8)
    bd58(st, 0, r7 + 3, r6 + 2, 0x08150D9B)   # (13, 10)
    bd58(st, 0, r7 + 3, r6 + 4, 0x08150D91)   # (13, 12)
    bd58(st, 0, r7 + 3, r6 + 6, 0x08150D96)   # (13, 14)
    bd58(st, 0, r7 + 1, r6, 0x08150DA0)       # (11, 8)
    bd58(st, 0, r7 + 1, r6 + 2, 0x08150DA2)   # (11, 10)
    bd58(st, 0, r7 + 1, r6 + 4, 0x08150DA4)   # (11, 12)
    bd58(st, 0, r7 + 1, r6 + 6, 0x08150DA6)   # (11, 14)
    bd58(st, 0, r7 + 8, r6, 0x08150DA8)       # (18, 8)
    bd58(st, 0, r7 + 8, r6 + 2, 0x08150DA2)   # (18, 10)
    bd58(st, 0, r7 + 8, r6 + 4, 0x08150DAA)   # (18, 12)
    bd58(st, 0, r7 + 8, r6 + 6, 0x08150DAE)   # (18, 14) flag-set stream


def astamp(st):
    """Palette-A restamp of the (13, 10) patch: after C03C, the four
    cells at Q2 row 10 cols 13-16 are rewritten with palette bank A
    (A09A A0BC A0A6 A0B5) — the same tiles C03C's stream 0x08150D9B
    produced, at selector 2. Modelled as BD58(2, 13, 10, 0x08150D9B).
    Evidence: the values match the snap byte-exact and are identical
    across five independent captures of this battle; the write itself
    is DMA/bulk (a value-gated framework watchpoint on the cell,
    addr 0x0201B25A value 0xA09A, did NOT trip during a verified
    reproduction of the battle), so the calling function is still
    unidentified."""
    bd58(st, 2, 13, 10, 0x08150D9B)


def build_battle_ground(field_staging):
    """Apply the field-spot battle setup sequence to a staging copy:
    setup function 1 runs BA58 then CB08; setup function 2 runs B710
    then the C03C patch stamper; a later DMA stamp applies the
    palette-A variant of the row-10 patch. The enemy platform strip
    (Q2 rows 18-21, cols 8-14) is NOT modelled: it is copied from a
    ROM template at 0x08150DCA with enemy-dependent cell substitutions
    whose writer is still unidentified (see BATTLE_BUILDER_TRACE.md,
    trace #4)."""
    st = Staging(field_staging)
    builder_ba58(st, 0, 7, 1)
    builder_cb08(st)
    builder_b710(st, 0, 10, 6)
    builder_c03c(st, 10, 6)
    astamp(st)
    return st


def quarter(st, addr):
    o = addr - STAGE_BASE
    return bytes(st.mem[o:o + 0x800])


def main():
    snap_name = 'battle1_entry'
    out_path = None
    args = sys.argv[1:]
    if '--snap' in args:
        snap_name = args[args.index('--snap') + 1]
    if '--out' in args:
        out_path = args[args.index('--out') + 1]

    field = open(f'{SNAP_DIR}/field.bin', 'rb').read()[:0x2000]
    truth = open(f'{SNAP_DIR}/{snap_name}.bin', 'rb').read()[:0x2000]

    st = build_battle_ground(field)
    if out_path:
        open(out_path, 'wb').write(st.mem)

    ok = True
    for name, addr in (('Q2', DEST_A), ('Q3', DEST_B)):
        got = quarter(st, addr)
        want = truth[addr - STAGE_BASE: addr - STAGE_BASE + 0x800]
        diffs = [i for i in range(1024)
                 if struct.unpack_from('<H', got, i * 2)[0]
                 != struct.unpack_from('<H', want, i * 2)[0]]
        print(f'{name}: {len(diffs)}/1024 cells differ from {snap_name}')
        for i in diffs[:40]:
            g = struct.unpack_from('<H', got, i * 2)[0]
            w = struct.unpack_from('<H', want, i * 2)[0]
            print(f'  cell {i} (row {i // 32}, col {i % 32}): '
                  f'decoded {g:04X} vs snap {w:04X}')
        if diffs:
            ok = False
    print('BYTE-EXACT' if ok else 'MISMATCH (see above)')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
