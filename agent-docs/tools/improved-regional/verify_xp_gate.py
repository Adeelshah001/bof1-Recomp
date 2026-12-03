"""Run the original level gate with locally reconstructed XP tables in RAM."""
from pathlib import Path
import sys
import struct
from audit_improved import HASHES,load
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB
from unicorn.arm_const import UC_ARM_REG_LR,UC_ARM_REG_R0,UC_ARM_REG_SP,UC_ARM_REG_PC

ROM=0x08000000
ACTOR=0x02001000
RETURN=0x02000000
PROFILES={
    'EU':(0x080E4200,0x2A9F0C,0x399A24),
    'JP':(0x0808283C,0x1E1FB8,0x2B5310),
}
USA_XP_TABLES=(0x1E3ED4,0x2D39EC)
N=8*98*3

def run_gate(rom, pc, level, xp):
    m=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
    for start,size in ((ROM,len(rom)),(0x02000000,0x40000),
                       (0x03000000,0x8000),(0x04000000,0x1000)):
        m.mem_map(start,size)
    m.mem_write(ROM,rom)
    m.mem_write(ACTOR+0x3C,b'\x06')
    m.mem_write(ACTOR+0xF2,struct.pack('<H',level))
    m.mem_write(ACTOR+0xFC,struct.pack('<I',xp))
    m.reg_write(UC_ARM_REG_R0,ACTOR)
    m.reg_write(UC_ARM_REG_SP,0x03007000)
    m.reg_write(UC_ARM_REG_LR,RETURN|1)
    m.emu_start(pc|1,RETURN,count=2000)
    assert m.reg_read(UC_ARM_REG_PC)==RETURN
    return m.reg_read(UC_ARM_REG_R0)

def threshold(image, table, current_level):
    off=table+(6*98+current_level-1)*3
    return int.from_bytes(image[off:off+3],'little')

def main():
    us, mod, eu, jp = [load(Path(path),h) for path,h in zip(sys.argv[1:],HASHES,strict=True)]
    for name,rom in (('EU',eu),('JP',jp)):
        entry,*tables=PROFILES[name]
        candidate=bytearray(rom)
        for a,b in zip(USA_XP_TABLES,tables,strict=True):
            assert us[a:a+N]==rom[b:b+N]
            candidate[b:b+N]=mod[a:a+N]
        for i,b in enumerate(tables):
            assert [threshold(rom,b,lv) for lv in (48,49)]==[874000,925000]
            assert [threshold(candidate,b,lv) for lv in (48,49)]==[874000,185000]
        print(name,'level 48/49 gate at 500000:',[run_gate(rom,entry,lv,500000) for lv in (48,49)],
              '->',[run_gate(bytes(candidate),entry,lv,500000) for lv in (48,49)])
        for variant in [rom, bytes(candidate)]:
            for level in (48,49):
                req=threshold(variant,tables[1],level)
                actual=[run_gate(variant,entry,level,xp) for xp in (req-1,req,req+1)]
                assert actual==[1,2,0],(name,level,req,actual)
    print('Actual guest gates returned below/equal/above correctly; candidate requirements regress.')

if __name__=='__main__':
    main()
