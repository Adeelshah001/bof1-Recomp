#!/usr/bin/env python3
"""Consolidated Job-1 diff analysis across all dump sets.
For every consecutive pair: changed bytes split audio/non-audio, and
ranges >=48B outside the audio region. Dirty (battle) pairs are
compared against each other to identify the battle-reload signature."""
import glob, json
CAP = '/home/hatch/workspace/bof-drive-assessment/assets/battle-backgrounds/captures'
BASE = 0x02000000
AUDIO_LO = 0x3E000  # offsets >= this = audio/PCM/mixer churn zone

def ranges_of(a, b, merge_gap=8, min_size=48):
    diff = [i for i in range(len(a)) if a[i] != b[i]]
    out = []
    if diff:
        s = p = diff[0]
        for i in diff[1:]:
            if i - p > merge_gap:
                out.append((s, p + 1)); s = i
            p = i
        out.append((s, p + 1))
    big = [(s, e) for s, e in out if e - s >= min_size and s < AUDIO_LO]
    return diff, big

def report(name, fa, fb, meta):
    a = open(fa, 'rb').read(); b = open(fb, 'rb').read()
    diff, big = ranges_of(a, b)
    audio = sum(1 for i in diff if i >= AUDIO_LO)
    print(f'== {name}: {meta}')
    print(f'   changed {len(diff)} (audio {audio}, non-audio {len(diff) - audio}); big non-audio ranges: {len(big)}')
    for s, e in sorted(big, key=lambda r: r[0]):
        print(f'     0x{BASE + s:08x}..0x{BASE + e:08x}  {e - s} B')
    return set((s, e) for s, e in big)

sets = [
    ('walk1', sorted(glob.glob(f'{CAP}/chunk_ewram_*.bin')),
     ['(2616,2352) start', '(2632,2224) +128N CLEAN', '(2620,2172) +52N 2 battles', '(2644,2172) +0 1 battle', '(2616,2172) +28W 1 battle']),
    ('walk2', [f'{CAP}/chunk2_s00.bin', f'{CAP}/chunk2_s01.bin', f'{CAP}/chunk2_w01.bin'],
     ['stationary t0', 'stationary +600f', '(2632,2192) +156N CLEAN']),
    ('east', sorted(glob.glob(f'{CAP}/chunkE_*.bin')),
     ['(2616,2348) start', '(2616,2284) +64N CLEAN', '(2712,2172) +150NE CLEAN', '(2840,2124) +141NE 1 battle']),
]
battle_sigs = []
for name, files, metas in sets:
    for i, (fa, fb) in enumerate(zip(files, files[1:])):
        sig = report(f'{name} {i}->{i+1}', fa, fb, metas[i + 1] if i + 1 < len(metas) else '')
        if 'battle' in (metas[i + 1] if i + 1 < len(metas) else ''):
            battle_sigs.append((f'{name} {i}->{i+1}', sig))
print()
print('battle-pair big-range overlap (signature common to all battle pairs):')
if battle_sigs:
    common = set.intersection(*[s for _, s in battle_sigs]) if len(battle_sigs) > 1 else battle_sigs[0][1]
    for s, e in sorted(common):
        print(f'  COMMON 0x{BASE + s:08x}..0x{BASE + e:08x}  {e - s} B')
    for name, sig in battle_sigs:
        extra = sig - common
        print(f'  {name}: {len(extra)} ranges not in common signature')
        for s, e in sorted(extra):
            print(f'    extra 0x{BASE + s:08x}..0x{BASE + e:08x}  {e - s} B')
print('DONE')
