"""Private growth-only extension: no XP table changes."""
import hashlib
import sys
from pathlib import Path
from audit_improved import HASHES,load
from build_preview import make

GROWTH={
    'eu':(2,0x2F1028,0x39A354),
    'jp':(3,0x2290D4,0x2B5C40),
}
USA=(0x22AFF0,0x2D431C)
N=8*13*7

def with_growth(base,usa,improved,region):
    out=bytearray(base)
    for s,t in zip(USA,GROWTH[region][1:],strict=True):
        if usa[s:s+N]!=base[t:t+N]:
            raise ValueError('Unexpected growth table')
        out[t:t+N]=improved[s:s+N]
    return bytes(out)

def main():
    profile,*paths=sys.argv[1:]
    p=Path(paths[-1])
    u,m,reg=[load(Path(path),HASHES[i]) for i,path in zip(
        (0,1,GROWTH[profile][0]),paths[:-1],strict=True)]
    old=make(u,m,reg,profile)
    new=with_growth(old,u,m,profile)
    assert sum(x!=y for x,y in zip(old,new,strict=True))==910
    with p.open('xb') as f:f.write(new)
    print(profile,hashlib.sha1(new).hexdigest())

if __name__=='__main__':main()
