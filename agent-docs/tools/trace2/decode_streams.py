#!/usr/bin/env python3
"""Decode the palette chunk streams consumed by USA 0x08028D14.
Stream format (from disassembly): cursor starts at u16 table[index];
then repeated (cmd byte, u16 src_offset) triples: copy (cmd&0x7F)*32 bytes
from srcbase+src_offset to shadow+dest_base+accum; continue while cmd&0x80."""
import struct
ROM = open('/home/hatch/workspace/bof-drive-assessment/roms/bof1_improved_usa.gba','rb').read()
BASE = 0x08000000
ANCHOR = 0x081A0E7C
def u16(addr): return struct.unpack_from('<H', ROM, addr - BASE)[0]
def u8(addr): return ROM[addr - BASE]

def decode(name, table, stream, index, dest_base):
    cursor = u16(table + index * 2)
    print(f"{name}: index {index} -> cursor 0x{cursor:04X} (stream base 0x{stream:08X})")
    pos = stream + cursor
    accum = 0
    n = 0
    while True:
        cmd = u8(pos); pos += 1
        src = u16(pos); pos += 2
        size = (cmd & 0x7F) * 32
        print(f"  chunk {n}: cmd 0x{cmd:02X} copy {size:4d} B from anchor+0x{src:04X} "
              f"(ROM 0x{ANCHOR+src:08X}) -> shadow+0x{dest_base+accum:03X}")
        accum += size; n += 1
        if not (cmd & 0x80) or n > 40: break
    print(f"  total {accum} bytes into banks {dest_base//32}..{(dest_base+accum)//32 - 1 if accum else dest_base//32}")

# Caller B pair0 (orchestrator path), MAP_ID 0 = overworld, dest bank1 (flag byte 0)
decode("B pair0", 0x0819FAB4, 0x0819FF6C, 0, 0x20)
# Caller B pair1, MAP_ID 0
decode("B pair1", 0x0819F604, 0x0819E1B4, 0, 0x20)
# Caller A (dest bank 3), indices 0..5 via sub-record byte +0xB
for i in range(6):
    decode("A", 0x0819FEA0, 0x081A0A40, i, 0x60)
# Caller C, MAP_ID 0, dest 0x180; table doubles as its own offset table
print(f"C entry[0] = 0x{u16(0x0821E038):04X} (0xFFFF would skip)")
decode("C", 0x0821E038, 0x0821E418, 0, 0x180)
