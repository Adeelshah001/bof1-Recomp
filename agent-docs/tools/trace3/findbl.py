import struct, sys
ROM = open('/home/hatch/workspace/bof-drive-assessment/roms/bof1_improved_usa.gba','rb').read()
target = int(sys.argv[1], 16)
hits = []
for off in range(0, len(ROM)-4, 2):
    hw1, hw2 = struct.unpack_from('<HH', ROM, off)
    if (hw1 & 0xF800) == 0xF000 and (hw2 & 0xF800) == 0xF800:
        imm = ((hw1 & 0x7FF) << 12) | ((hw2 & 0x7FF) << 1)
        if imm & 0x400000: imm -= 0x800000
        if 0x08000000 + off + 4 + imm == target:
            hits.append(0x08000000 + off)
print(' '.join(hex(h) for h in hits))
