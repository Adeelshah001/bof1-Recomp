// Local fixture for both default and OpenGL renderer paths. It derives the
// expected menu colors from the validated local ROM; no art is checked in.
#include "bof1r_recomp_menu.h"
#include <cassert>
#include <cstdio>
#include <fstream>
#include <iterator>
#include <vector>

int main(int argc, char** argv) {
    assert(argc == 2);
    std::ifstream file(argv[1], std::ios::binary);
    std::vector<std::uint8_t> rom(std::istreambuf_iterator<char>{file}, {});
    assert(rom.size() == 4194304);
    assert(SDL_Init(SDL_INIT_VIDEO) == 0);
    auto* screen = SDL_CreateWindow("Menu blend QA", 0, 0, 240, 160, 0);
    assert(screen);
    auto* renderer = SDL_CreateRenderer(screen, -1, 0);
    assert(renderer);
    SDL_RendererInfo info{};
    SDL_GetRendererInfo(renderer, &info);
    Bof1rRecompMenu menu;
    menu.rom = rom.data();
    SDL_SetRenderDrawColor(renderer, 44, 144, 224, 255);
    SDL_RenderClear(renderer);
    menu.render(renderer, 0, 0, 240, 160, false);
    std::vector<std::uint32_t> pixels(240 * 160);
    assert(SDL_RenderReadPixels(renderer, nullptr, SDL_PIXELFORMAT_ARGB8888,
                                pixels.data(), 240 * 4) == 0);
    int panel=0, transparent=0, foreground=0, max_error=0;
    constexpr int bg[3]={44,144,224};
    auto index_at = [&](std::size_t off, int x, int y) {
        return (rom[off + y * 4 + x / 2] >> ((x & 1) * 4)) & 15;
    };
    auto rgb_at = [&](std::size_t palette, int index, int k) {
        unsigned v = rom[palette+index*2] | unsigned(rom[palette+index*2+1])<<8;
        v = (v >> (k*5)) & 31;
        return int((v<<3)|(v>>2));
    };
    for (int y=0;y<64;++y) for(int x=0;x<144;++x) {
        // Inspect top rows excluding text and a clear strip of the selected row.
        if (!(y<8 || (y>=24 && y<40 && x>=96 && x<112))) continue;
        const int sx = x<8?0:x>=136?2:1;
        const int sy = y<8?0:1;
        int index=index_at(0x23F688+(sy*3+sx)*32,x%8,y%8);
        int cursor=y>=24?index_at(y<32?0x14B9B0:0x14B9B4,x%8,y%8):0;
        auto dst=pixels[(48+y)*240+48+x];
        for(int k=0;k<3;++k){
            int expected=cursor ? rgb_at(0x14BAF4,cursor,k) :
                index ? std::min(255,(15*rgb_at(0x14BA34,index,k)+6*bg[k])/16) : bg[k];
            int actual=(dst>>(16-8*k))&255;
            int error=std::abs(actual-expected);
            assert(error <= (cursor||!index ? 0 : 3));
            max_error=std::max(max_error,error);
        }
        if(cursor)++foreground;else if(index)++panel;else++transparent;
    }
    assert(panel>500 && foreground>50);
    int wide_glyph_pixels=0;
    for (int y=0;y<16;++y) for (int x=0;x<8;++x) {
        // 'W' crosses a tilemap row boundary; check both halves.
        const int index=index_at(y<8 ? 0x231E68 : 0x232268,x,y%8);
        if (!index) continue;
        ++wide_glyph_pixels;
        const auto dst=pixels[(48+24+y)*240+48+8+x];
        for(int k=0;k<3;++k)
            assert(int((dst>>(16-8*k))&255)==rgb_at(0x14B9D4,index,k));
    }
    assert(wide_glyph_pixels>20);
    std::printf("%s: panel=%d foreground=%d transparent=%d max RGB error=%d/255\n",
                info.name,panel,foreground,transparent,max_error);
    menu.reset_textures();
    SDL_DestroyRenderer(renderer);
    SDL_DestroyWindow(screen);
    SDL_Quit();
}
