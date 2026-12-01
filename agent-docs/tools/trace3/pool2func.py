#!/usr/bin/env python3
"""Map literal-pool addresses to containing recomp functions (symbol_map.cpp)."""
import re, struct, bisect, sys
SM = open('/home/hatch/rehearsals/battle1/BOF1R/LocalBuild/BOF1R_Recomp/generated/symbol_map.cpp').read()
starts = sorted(set(int(m.group(1), 16) for m in re.finditer(r'\{(0x[0-9A-Fa-f]+)u, "gf_', SM)))
ROM = open('/home/hatch/workspace/bof-drive-assessment/roms/bof1_improved_usa.gba','rb').read()
BASE = 0x08000000
def owner(addr):
    i = bisect.bisect_right(starts, addr) - 1
    return starts[i] if i >= 0 else None
for t in [int(x, 16) for x in sys.argv[1:]]:
    hits = []
    for off in range(0, len(ROM) - 4, 2):
        if struct.unpack_from('<I', ROM, off)[0] == t:
            hits.append(BASE + off)
    print(f"== 0x{t:08X}: {len(hits)} pool words")
    by = {}
    for h in hits:
        by.setdefault(owner(h), []).append(h)
    for fn, ps in sorted(by.items(), key=lambda kv: (kv[0] is None, kv[0])):
        print(f"   fn {hex(fn) if fn else '?'}: pools {[hex(p) for p in ps]}")
