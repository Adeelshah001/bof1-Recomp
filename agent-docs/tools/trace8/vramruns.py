#!/usr/bin/env python3
"""Inventory ROM-sourced runs (>=192B) in a VRAM dump's charbase region."""
import sys
rom = open('/home/hatch/workspace/bof-drive-assessment/roms/bof1_improved_usa.gba','rb').read()
def runs(vram, lo=0x4000, hi=0xC000, win=192):
    out = []
    a = lo
    while a < hi:
        j = rom.find(vram[a:a+win])
        if j == -1:
            a += 32
            continue
        n = win
        while a + n < hi and rom[j+n] == vram[a+n]: n += 1
        out.append((a, 0x08000000 + j, n))
        a += (n // 32) * 32
    return out
if __name__ == '__main__':
    for p in sys.argv[1:]:
        v = open(p, 'rb').read()
        print(f'== {p.split("/")[-1]}')
        for a, r, n in runs(v):
            print(f'   VRAM 0x{a:04X} <- ROM 0x{r:08X}  {n}B')
