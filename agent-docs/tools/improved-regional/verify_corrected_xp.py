"""Verify corrected XP in USA and create/test private EU and JP candidates."""
import argparse
import hashlib
from pathlib import Path

from audit_improved import HASHES, load
from build_preview import make
from make_growth_preview import with_growth
from verify_xp_gate import N, PROFILES, USA_XP_TABLES, run_gate

FIXED_US_SHA1 = "bd6d17d50ba138cd878ca6d810a0becd93d49f38"
USA_GATE = 0x0808292C

def read_table(rom, base, actor, level):
    at = base + 3 * (actor * 98 + level - 2)
    return int.from_bytes(rom[at:at + 3], "little")

def verify(rom, entry, tables):
    display, battle = tables
    assert rom[display:display + N] == rom[battle:battle + N]
    for actor in range(8):
        entries = [read_table(rom,battle,actor,lv) for lv in range(2,100)]
        assert all(a < b for a,b in zip(entries,entries[1:]))
    assert [read_table(rom,battle,6,lv) for lv in (48,49,50)] == [171458,178367,185000]
    for level in (47,48,49,50,98):
        goal = read_table(rom,battle,6,level + 1)
        assert [run_gate(rom,entry,level,xp) for xp in (goal-1,goal,goal+1)] == [1,2,0]
    assert run_gate(rom,entry,99,874000)==1

def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('stock_usa','improved_usa','stock_eu','stock_jp','corrected_usa','out'):
        p.add_argument(key,type=Path)
    a=p.parse_args()
    us,m,eu,jp=[load(path,h) for path,h in zip(
        (a.stock_usa,a.improved_usa,a.stock_eu,a.stock_jp),HASHES,strict=True)]
    fixed=load(a.corrected_usa,FIXED_US_SHA1)
    verify(fixed,USA_GATE,USA_XP_TABLES)
    print('USA',FIXED_US_SHA1)
    a.out.mkdir(exist_ok=False)
    for region,stock in (('eu',eu),('jp',jp)):
        entry,*tables=PROFILES[region.upper()]
        base=with_growth(make(us,m,stock,region),us,m,region)
        rom=bytearray(base)
        for origin,target in zip(USA_XP_TABLES,tables,strict=True):
            assert stock[target:target+N]==us[origin:origin+N]
            rom[target:target+N]=fixed[origin:origin+N]
        rom=bytes(rom)
        verify(rom,entry,tables)
        with (a.out/f'{region}-xp-preview.gba').open('xb') as handle:handle.write(rom)
        print(region,hashlib.sha1(rom).hexdigest())

if __name__=='__main__':main()
