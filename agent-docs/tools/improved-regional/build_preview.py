"""Private Improved 2.2 regional gameplay prototype, not a complete port."""
import argparse
import hashlib
from pathlib import Path
from audit_improved import HASHES, load

# These roles were independently matched against each region's lookup rules
# or source, not by transplanting the USA IPS ranges.
PROFILES = {
    'eu': (2, (0x20B1B8,0x20B278), (0x2E56B4,0x2E6B34), 0xE8594),
    'jp': (3, (0x149F50,0x14A010), (0x21D760,0x21EBE0), 0x84020),
}

def make(stock_usa, mod, stock, profile):
    _, palettes, equipment, cap = PROFILES[profile]
    out = bytearray(stock)

    def transfer(src,dst,size):
        if stock[dst:dst+size] != stock_usa[src:src+size]:
            raise ValueError(f'Stock table mismatch at 0x{dst:X}')
        out[dst:dst+size] = mod[src:src+size]

    for src,dst,ids in zip((0x14BA34,0x14BAF4), palettes, ((4,5,6),(6,)), strict=True):
        if stock[dst:dst+32] != stock_usa[src:src+32]:
            raise ValueError('Palette context mismatch')
        for i in ids:
            transfer(src+i*2,dst+i*2,2)

    # Locale-identical Japanese backing labels are followed by distinct
    # stats fields; copy only final weight and attack/defense bytes.
    for src,dst,rows in zip((0x21F67C,0x220AFC),equipment,(142,96),strict=True):
        size = rows*16
        if stock[dst:dst+size] != stock_usa[src:src+size]:
            raise ValueError('Equipment context mismatch')
        for i in range(rows):
            transfer(src+i*16+14,dst+i*16+14,2)

    transfer(0x84114,cap,4)
    if stock[:0xC0] != out[:0xC0]:
        raise ValueError('Region header changed')
    return bytes(out)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('profile',choices=PROFILES)
    for name in ('stock_usa','improved_usa','stock_region','output'):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    us, mod, stock = [load(path,HASHES[i]) for i,path in
                      zip((0,1,PROFILES[a.profile][0]),(a.stock_usa,a.improved_usa,a.stock_region),strict=True)]
    updated = make(us, mod, stock, a.profile)
    digest = hashlib.sha1(updated).hexdigest()
    expected = {'eu': '047bef19aed1ecd6badb96893ba446bf61940617',
                'jp': '9e3993738a633635909f99b2d4b9c583bed68c2e'}[a.profile]
    if digest != expected:
        raise ValueError('Produced an unexpected regional prototype')
    with a.output.open('xb') as f:
        f.write(updated)
    print(f'{a.profile}: sha1={digest} '
          f'changed={sum(x!=y for x,y in zip(updated,stock,strict=True))}')

if __name__=='__main__':
    main()
