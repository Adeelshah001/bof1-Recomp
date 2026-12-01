#!/usr/bin/env python3
"""Diff consecutive chunk_ewram_NN.bin dumps: changed ranges + per-4KB
block density. Flags map-shaped rewrites vs actor/audio noise."""
import sys, glob, json
CAP = '/home/hatch/workspace/bof-drive-assessment/assets/battle-backgrounds/captures'
BASE = 0x02000000
AUDIO = (0x0203E000, 0x02040000)  # SoundInfo + PCM ring + mixer shadows

def ranges(a, b, merge_gap=8):
    diff = [i for i in range(len(a)) if a[i] != b[i]]
    if not diff:
        return [], 0
    out = []
    s = p = diff[0]
    for i in diff[1:]:
        if i - p > merge_gap:
            out.append((s, p + 1))
            s = i
        p = i
    out.append((s, p + 1))
    return out, len(diff)

files = sorted(glob.glob(f'{CAP}/chunk_ewram_*.bin'))
log = json.load(open(f'{CAP}/chunk_walk_log.json'))
posmap = {e['tag']: (e['pos'], e['note']) for e in log}
for fa, fb in zip(files, files[1:]):
    a = open(fa, 'rb').read(); b = open(fb, 'rb').read()
    ta = fa.split('chunk_')[-1][:-4]; tb = fb.split('chunk_')[-1][:-4]
    rs, total = ranges(a, b)
    big = [(s, e) for s, e in rs if e - s >= 48]
    in_audio = sum(1 for i in range(len(a)) if a[i] != b[i] and AUDIO[0] - BASE <= i < AUDIO[1] - BASE)
    print(f'== {ta} {posmap.get(ta)} -> {tb} {posmap.get(tb)}')
    print(f'   changed bytes: {total} (in audio region: {in_audio}); ranges: {len(rs)}; ranges>=48B: {len(big)}')
    for s, e in sorted(big, key=lambda r: r[1] - r[0], reverse=True)[:14]:
        print(f'     {hex(BASE + s)}..{hex(BASE + e)}  {e - s} B')
    # per-16KB block density, top 6 outside audio
    blocks = {}
    for i in range(len(a)):
        if a[i] != b[i]:
            blocks[i // 0x4000] = blocks.get(i // 0x4000, 0) + 1
    top = sorted(blocks.items(), key=lambda kv: -kv[1])[:6]
    print('   top 16KB blocks:', [(hex(BASE + k * 0x4000), v) for k, v in top])
print('DONE')
