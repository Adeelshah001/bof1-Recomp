"""Trace #7: scene-family pairing decoder (palette streams + tile chains).

Implements, from the disassembly read in trace #7:
- palette decoder 0x08028D14 stream walk (anchor 0x081A0E7C)
- tile loader 0x08028B94 chain walk (records 0x0819D980, data 0x0815327C)
  with the byte3 / 0x08037754 / expander (0x08029268) branch logic;
  0x08037754 is event-dependent, so it is a parameter (t754_index for
  the loader-index call, t754_map for the MAP_ID call in the expander).
"""
import struct

ROM = open('/home/hatch/workspace/bof-drive-assessment/roms/bof1_improved_usa.gba', 'rb').read()
B = 0x08000000
ANCHOR = 0x081A0E7C
RECORDS = 0x0819D980
DATA = 0x0815327C

def u8(a): return ROM[a - B]
def u16(a): return struct.unpack_from('<H', ROM, a - B)[0]
def u32(a): return struct.unpack_from('<I', ROM, a - B)[0]
def rom(a, n): return ROM[a - B:a - B + n]

# ---------- palette streams ----------
def walk_palette(table, stream, index, dest):
    """Returns list of (dest_off, src_anchor_off, size) chunks."""
    cursor = u16(table + index * 2)
    pos = stream + cursor
    accum, out = 0, []
    while True:
        cmd = u8(pos); src = u16(pos + 1); pos += 3
        size = (cmd & 0x7F) * 32
        if size: out.append((dest + accum, src, size))
        accum += size
        if not (cmd & 0x80): break
    return out

def palette_shadow(chunks_list):
    """Apply chunk lists in order to a 512-byte shadow; return bytes."""
    sh = bytearray(512)
    for chunks in chunks_list:
        for dest, src, size in chunks:
            sh[dest:dest + size] = rom(ANCHOR + src, size)
    return bytes(sh)

# caller A: table 0x0819FEA0 stream 0x081A0A40 dest 0x60, index = battle byte
def pal_A(idx): return walk_palette(0x0819FEA0, 0x081A0A40, idx, 0x60)
# caller B pair0: table 0x0819FAB4 stream 0x0819FF6C dest 0x20, index = MAP_ID
def pal_B(mid): return walk_palette(0x0819FAB4, 0x0819FF6C, mid, 0x20)
# caller C: table 0x0821E038 doubles as cursor table, stream 0x0821E418 dest 0x180
def pal_C(mid):
    if u16(0x0821E038 + mid * 2) == 0xFFFF: return []
    return walk_palette(0x0821E038, 0x0821E418, mid, 0x180)

# zone swapper 0x08028F48: v = table[zone]; banks 4..7 group sources
def zone_swap(zone):
    v = u8(0x081A7A7C + zone)
    out = []
    for g in range(4):
        srcbyte = u8(0x081A7A7C + 0x100 + (v & 3) * 64 + g)
        out.append((0x80 + g * 0x20, srcbyte << 5, 32))  # dest bank 4+g
    return v, out

# ---------- tile chains ----------
def tile_chain(table1, stream2, index, t754_index=0xFF, t754_map=0xFF):
    """Walk one loader call. Returns list of dicts per record:
    {subindex, src_ofs, byte3, size, dest_vram_off, flag, transformed}"""
    offset = u16(table1 + index * 2)
    pos = stream2 + offset
    out = []
    while True:
        subindex = u16(pos); byte2 = u8(pos + 2); pos += 3
        rec = RECORDS + subindex * 6
        src_ofs = u8(rec) | (u8(rec + 1) << 8) | (u8(rec + 2) << 16)
        byte3 = u8(rec + 3)
        size = u16(rec + 4)
        transformed = False
        if byte3 != 0 and t754_index != 0xFF:
            size *= 2; flag = 2; transformed = True
        else:
            # expander 0x08029268
            flag = 1
            if t754_map != 0xFF:
                size *= 2; flag = 2; transformed = True
        dest = ((byte2 & 0x7F) << (8 + flag))
        out.append(dict(subindex=subindex, src_ofs=src_ofs, byte3=byte3,
                        size=size, dest=dest, flag=flag,
                        transformed=transformed, byte2=byte2,
                        rom_src=DATA + src_ofs))
        if not (byte2 & 0x80): break
    return out

# caller A tiles: table1 0x0819F9E4 stream2 0x0819F3A8, index = battle byte
def tiles_A(idx, **kw): return tile_chain(0x0819F9E4, 0x0819F3A8, idx, **kw)
# caller B tiles: table1 0x0819F604 stream2 0x0819E1B4, index = MAP_ID
def tiles_B(mid, **kw): return tile_chain(0x0819F604, 0x0819E1B4, mid, **kw)

if __name__ == '__main__':
    print('flag[0] =', hex(u8(0x080F92D4)))
    print('pal_B(0):', [(hex(d), hex(s), n) for d, s, n in pal_B(0)])
    print('pal_A(4):', [(hex(d), hex(s), n) for d, s, n in pal_A(4)])
    print('pal_C(0):', [(hex(d), hex(s), n) for d, s, n in pal_C(0)])
    print('tiles_B(0):', tiles_B(0))
    print('tiles_A(4):', tiles_A(4))
    print('tiles_A(0):', tiles_A(0))
