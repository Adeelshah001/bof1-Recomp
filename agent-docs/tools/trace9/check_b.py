#!/usr/bin/env python3
"""Trace #9 step 5: shadow A vs B relationships in bright/dark snapshots."""
import struct
BASE = '/home/hatch/workspace/bof-drive-assessment/assets/battle-backgrounds/captures'
be = open(f'{BASE}/brightb_ewram.bin', 'rb').read()
de = open(f'{BASE}/darkb_ewram.bin', 'rb').read()
bi = open(f'{BASE}/brightb_iwram.bin', 'rb').read()
di = open(f'{BASE}/darkb_iwram.bin', 'rb').read()

def bank(pal, k): return pal[k * 32:(k + 1) * 32]
def cols(b): return list(struct.unpack('<16H', b))

bA, bB = be[0x20FC0:0x20FC0 + 512], be[0x211C0:0x211C0 + 512]
dA, dB = de[0x20FC0:0x20FC0 + 512], de[0x211C0:0x211C0 + 512]
print('bright: shadow A == shadow B banks:', [k for k in range(16) if bank(bA, k) == bank(bB, k)])
print('dark:   shadow A == shadow B banks:', [k for k in range(16) if bank(dA, k) == bank(dB, k)])
print('dark A bank4 diff entries vs bright A bank4:',
      [i for i in range(16) if cols(bank(dA, 4))[i] != cols(bank(bA, 4))[i]])
print('dark B bank13 == dark A bank13:', bank(dB, 13) == bank(dA, 13),
      '| bright B bank13 == bright A bank13:', bank(bB, 13) == bank(bA, 13))
print('byte 0x030043DC (shadow select): bright=0x%02x dark=0x%02x' % (bi[0x43DC], di[0x43DC]))
# other IWRAM bytes in the effects-library neighbourhood worth a look
for off in (0x43DC, 0x3FAC, 0x1624, 0x16AC, 0x0806):
    print(f'  IWRAM 0x{0x03000000+off:08x}: bright={bi[off:off+4].hex()} dark={di[off:off+4].hex()}')
