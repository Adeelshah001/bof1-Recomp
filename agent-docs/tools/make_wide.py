import struct, sys
from PIL import Image
def load(vram_path, pal_path):
    return open(vram_path,'rb').read(), open(pal_path,'rb').read()
def render(vram, pal, cols, rows=32):
    def color(i):
        v=struct.unpack_from('<H',pal,i*2)[0]
        return ((v&31)<<3|7, ((v>>5)&31)<<3|7, ((v>>10)&31)<<3|7)
    W=len(cols)*8; H=rows*8
    img=Image.new('RGB',(W,H)); px=img.load()
    char_off=0x4000; scr_off=0x800
    for ty in range(rows):
        for out_tx,src_tx in enumerate(cols):
            e=struct.unpack_from('<H',vram,scr_off+(ty*32+src_tx)*2)[0]
            tile=e&0x3FF; hf=bool(e&0x400); vf=bool(e&0x800); bank=(e>>12)&15
            toff=char_off+tile*32
            for y in range(8):
                for x in range(0,8,2):
                    byte=vram[toff+y*4+x//2]
                    for k,ci in enumerate((byte&15, byte>>4)):
                        xx=out_tx*8+x+k; yy=ty*8+y
                        if hf: xx=out_tx*8+7-(x+k)
                        if vf: yy=ty*8+7-y
                        px[xx,yy]=color(bank*16+ci) if ci else (0,0,0)
    return img
def wide(vram_path, pal_path, out_prefix):
    vram,pal=load(vram_path,pal_path)
    orig_cols=list(range(32))
    orig=render(vram,pal,orig_cols).crop((0,0,240,160))
    # extend: 2 extra tile cols each side, continuing each row from a nearby interior column
    ext_cols=[2,5]+orig_cols+[26,29]
    wide_full=render(vram,pal,ext_cols)
    # original 256-wide sits at x=16 in the 288 canvas; take centered 284x160 around original center (128+16=144)
    wide=wide_full.crop((144-142,0,144+142,160))
    orig.save(f'{out_prefix}_orig.png'); wide.save(f'{out_prefix}_wide.png')
    comp=Image.new('RGB',(284,160*2+8),(24,24,24))
    comp.paste(orig.resize((240,160)),(22,0)); comp.paste(wide,(0,168))
    comp=comp.resize((284*2,(328)*2),Image.NEAREST)
    comp.save(f'{out_prefix}_compare.png')
    print(out_prefix,"done")
wide('vramB2.bin','palB2.bin','sample1')
wide('vramA2.bin','palA2.bin','sample2')
