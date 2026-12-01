import struct
from PIL import Image
def tileset(vram_path, pal_path, out):
    vram=open(vram_path,'rb').read(); pal=open(pal_path,'rb').read()
    def color(bank,i):
        v=struct.unpack_from('<H',pal,(bank*16+i)*2)[0]
        return ((v&31)<<3|7, ((v>>5)&31)<<3|7, ((v>>10)&31)<<3|7)
    # render 512 tiles of charbase1 (0x4000), each with its most common bank unknown -> use bank from tilemap usage; simple: bank 0..: find banks used per tile from BG2 tilemap
    banks={}
    for i in range(1024):
        e=struct.unpack_from('<H',vram,0x800+i*2)[0]
        banks[e&0x3FF]=(e>>12)&15
    img=Image.new('RGB',(32*8,16*8)); px=img.load()
    for t in range(512):
        bank=banks.get(t,0); toff=0x4000+t*32
        ox=(t%32)*8; oy=(t//32)*8
        for y in range(8):
            for x in range(0,8,2):
                byte=vram[toff+y*4+x//2]
                for k,ci in enumerate((byte&15, byte>>4)):
                    px[ox+x+k,oy+y]=color(bank,ci) if ci else (0,0,0)
    img=img.resize((256*3,128*3),Image.NEAREST); img.save(out)
    used=sorted(banks.items())
    print(out, "distinct tiles used in tilemap:", len(used))
    print("tile->bank:", used)
import sys
tileset('vramA2.bin','palA2.bin','tilesetA.png')
