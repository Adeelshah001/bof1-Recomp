#!/usr/bin/env python3
"""Private audit only: rank possible matches. Never write to a ROM."""
import argparse
import hashlib
import json
import zipfile
from pathlib import Path

HASHES = (
    "b30533f68037b47d5439bab0182169e4a643a38d",
    "9344dcd2c815e6a5f54ead51dc45d734c3141506",
    "fdc7e7b6ab680229dcd159eb4dd7d1967b9e88ee",
    "b09dc97ab42f5e32dc6254d09b0b195295b24932",
)
PATCH_HASH = "bae4a2bbbef02b780f90af9ac3bc8c35a0112289"

def load(path, expected):
    if path.suffix.lower() == '.zip':
        with zipfile.ZipFile(path) as z:
            [member] = [i for i in z.infolist()
                        if i.filename.lower().endswith('.gba') and i.file_size == 0x400000]
            rom = z.read(member)
    else:
        rom = path.read_bytes()
    if len(rom) != 0x400000 or hashlib.sha1(rom).hexdigest() != expected:
        raise ValueError(f'{path.name}: unrecognized ROM')
    return rom

def apply_reference(rom, patch):
    if hashlib.sha1(patch).hexdigest() != PATCH_HASH or not patch.startswith(b'PATCH'):
        raise ValueError('Not the verified Improved 2.2 patch')
    out = bytearray(rom)
    touched = bytearray(len(rom))
    pos = 5
    while patch[pos:pos+3] != b'EOF':
        addr, n = int.from_bytes(patch[pos:pos+3], 'big'), int.from_bytes(patch[pos+3:pos+5], 'big')
        pos += 5
        if n:
            payload = patch[pos:pos+n]
            pos += n
        else:
            n = int.from_bytes(patch[pos:pos+2], 'big')
            payload = patch[pos+2:pos+3] * n
            pos += 3
        if not n or len(payload) != n or addr+n > len(rom):
            raise ValueError('IPS record is invalid')
        out[addr:addr+n] = payload
        touched[addr:addr+n] = b'\x01' * n
    if pos + 3 != len(patch):
        raise ValueError('Unexpected IPS footer')
    return bytes(out), sum(touched)

def ranges(old, new, gap):
    result = []
    for pos, (a,b) in enumerate(zip(old,new,strict=True)):
        if a == b:
            continue
        if result and pos - result[-1][1] <= gap:
            result[-1][1] = pos+1
        else:
            result.append([pos,pos+1])
    return result

def unique_mapping(source, target, lo, hi):
    # Require both flanks and all intervening stock bytes to match exactly.
    # Even a match is a research lead, not proof of behavior or safe relocation.
    for flank in (32,24,16):
        if lo < flank or hi+flank > len(source):
            continue
        anchor = source[lo-flank:hi+flank]
        if len(set(anchor[:flank])) < 5 or len(set(anchor[-flank:])) < 5:
            continue
        u = source.find(anchor)
        if u != lo-flank or source.find(anchor, u+1) != -1:
            continue
        t = target.find(anchor)
        if t != -1 and target.find(anchor,t+1) == -1:
            return hex(t+flank)
    return None

def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('stock_usa','improved_usa','stock_eu','stock_jp','ips'):
        p.add_argument(arg,type=Path)
    p.add_argument('--output',required=True,type=Path)
    a = p.parse_args()
    us, improved, eu, jp = [load(getattr(a,k),h) for k,h in zip(
        ('stock_usa','improved_usa','stock_eu','stock_jp'), HASHES, strict=True)]
    reconstructed, written = apply_reference(us, a.ips.read_bytes())
    if improved != reconstructed:
        raise ValueError('Patch did not reproduce the reference ROM')
    changes = ranges(us, improved, 0)
    clusters = ranges(us, improved, 8)
    rows = [{'start':hex(lo),'end_exclusive':hex(hi),'exact_abfx':unique_mapping(us,eu,lo,hi),
             'exact_abfj':unique_mapping(us,jp,lo,hi)} for lo,hi in clusters]
    result = {'warning':'Exact matches are candidates only. No regional ROM was modified.',
              'ips_unique_addresses':written,'actual_changed_bytes':sum(hi-lo for lo,hi in changes),
              'contiguous_runs':len(changes),'nearby_clusters':len(rows),
              'abfx_exact_clusters':sum(r['exact_abfx'] is not None for r in rows),
              'abfj_exact_clusters':sum(r['exact_abfj'] is not None for r in rows),
              'clusters': rows}
    with a.output.open('x') as f:
        json.dump(result,f,indent=2)
        f.write('\n')
    print({k:v for k,v in result.items() if k!='clusters'})

if __name__ == '__main__':
    main()
