#!/usr/bin/env python3
"""Find EWRAM regions static across all field-spot dumps but different in the alcove map."""
CAP = '/home/hatch/workspace/bof-drive-assessment/assets/battle-backgrounds/captures'

def load(p):
    return open(f'{CAP}/{p}', 'rb').read()

A = load('mapf_ewram_a.bin'); B = load('mapf_ewram_b.bin')
C = load('mapf_ewram_c.bin'); D = load('mapf_ewram_d.bin')
ALC = load('map_ewram_a.bin')  # different map (shrine alcove), overworld state

n = len(A)
static = bytearray(n)
for i in range(n):
    if A[i] == B[i] == C[i] == D[i] and A[i] != ALC[i]:
        static[i] = 1

# contiguous spans >= 128 bytes
spans = []
i = 0
while i < n:
    if static[i]:
        j = i
        while j < n and static[j]:
            j += 1
        if j - i >= 128:
            spans.append((i, j))
        i = j
    else:
        i += 1
print(f'{len(spans)} candidate spans (>=128B), total {sum(e - s for s, e in spans)} bytes')
for s, e in sorted(spans, key=lambda t: t[1] - t[0], reverse=True)[:20]:
    print(f'  0x{0x02000000 + s:08X}..0x{0x02000000 + e:08X}  ({e - s} B)')
