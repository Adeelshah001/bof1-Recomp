#!/usr/bin/env python3
"""Annotate dis.py output with literal-pool values."""
import re, subprocess, sys
rom = open('/home/hatch/workspace/bof-drive-assessment/roms/bof1_improved_usa.gba','rb').read()
def u32(a): return int.from_bytes(rom[a-0x08000000:a-0x08000000+4],'little')
def u16(a): return int.from_bytes(rom[a-0x08000000:a-0x08000000+2],'little')
out = subprocess.run(['python3','dis.py']+sys.argv[1:],capture_output=True,text=True).stdout
for line in out.splitlines():
    m = re.search(r'@ \((0x[0-9a-f]+)\)', line)
    if m:
        a = int(m.group(1),16)
        line += f'   ; =0x{u32(a):08X}'
    print(line)
