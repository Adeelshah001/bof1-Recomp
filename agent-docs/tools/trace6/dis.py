#!/usr/bin/env python3
"""Disassemble a fixed Thumb/ARM window of the USA ROM: dis.py 0xADDR [len_hex] [t|a]"""
import subprocess, sys
OBJDUMP = '/home/hatch/workspace/mmbcc-decomp/tools/host/sysroot/usr/bin/arm-none-eabi-objdump'
addr = int(sys.argv[1], 16)
ln = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x200
mode = sys.argv[3] if len(sys.argv) > 3 else 't'
args = [OBJDUMP, '-D', '-b', 'binary', '-m', 'arm',
        '--adjust-vma=0x08000000', f'--start-address={addr}', f'--stop-address={addr + ln}',
        '/home/hatch/workspace/bof-drive-assessment/roms/bof1_improved_usa.gba']
if mode == 't': args.insert(2, '-Mforce-thumb')
out = subprocess.run(args, capture_output=True, text=True).stdout
print('\n'.join(l for l in out.splitlines() if '\t' in l))
