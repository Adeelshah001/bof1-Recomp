import struct, sys
from PIL import Image
vram=open('battle_vram.bin','rb').read()
pal=open('battle_pal.bin','rb').read()
def color(i):
    v=struct.unpack_from('<H',pal,i*2)[0]
    r=(v&31)<<3; g=((v>>5)&31)<<3; b=((v>>10)&31)<<3
    return (r|7,g|7,b|7)
bgs=[("BG0",3,2),("BG1",3,3),("BG2",1,1),("BG3",1,0)]
for name,charbase,screenbase in bgs:
    img=Image.new('RGB',(256,256))
    px=img.load()
    char_off=charbase*0x4000; scr_off=screenbase*0x800
    for ty in range(32):
        for tx in range(32):
            e=struct.unpack_from('<H',vram,scr_off+(ty*32+tx)*2)[0]
            tile=e&0x3FF; hf=bool(e&0x400); vf=bool(e&0x800); bank=(e>>12)&15
            toff=char_off+tile*32
            for y in range(8):
                for x in range(0,8,2):
                    byte=vram[toff+y*4+x//2]
                    for k,ci in enumerate((byte&15, byte>>4)):
                        xx=tx*8+x+k; yy=ty*8+y
                        if hf: xx=tx*8+7-(x+k)
                        if vf: yy=ty*8+7-y
                        px[xx,yy]=color(bank*16+ci) if ci else (0,0,0)
    img.crop((0,0,240,160)).save(f'layer_{name}.png')
    img.save(f'layer_{name}_full.png')
    print(name,"rendered")
