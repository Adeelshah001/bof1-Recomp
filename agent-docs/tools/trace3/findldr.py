import struct, sys
ROM = open('/home/hatch/workspace/bof-drive-assessment/roms/bof1_improved_usa.gba','rb').read()
# find Thumb ldr rX,[pc,#imm] whose target == pool address given
pool = int(sys.argv[1], 16)
po = pool - 0x08000000
hits = []
for off in range(0, len(ROM)-2, 2):
    hw = struct.unpack_from('<H', ROM, off)[0]
    if (hw & 0xF800) == 0x4800:  # ldr rX, [pc, #imm8*4]
        imm = (hw & 0xFF) * 4
        pc = 0x08000000 + off
        tgt = ((pc + 4) & ~3) + imm
        if tgt == pool:
            hits.append(pc)
print(' '.join(hex(h) for h in hits))
