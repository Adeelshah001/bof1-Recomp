#undef NDEBUG
#define SDL_MAIN_HANDLED
#include "bof1r_recomp_menu.h"
#include "host_window.h"

#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <vector>

int main() {
    SDL_SetMainReady();
    std::vector<std::uint8_t> art(0x400000);
    gbarecomp::HostWindow window;
    assert(window.open(1));
    window.configure_bof1r_menu(art.data(), art.size(), 1, false, false, nullptr);
    window.pump();

    // Only digit glyphs 2 and 4 are colored, so this does not assume a fixed
    // screen position or the old menu's row spacing.
    const auto& eu = Bof1rRecompMenu::assets[1];
    art[eu.font + 2 * 32] = 1;
    art[eu.font + 4 * 32] = 2;
    art[eu.fontpal + 2] = 31;
    art[eu.fontpal + 4] = 0xE0;
    art[eu.fontpal + 5] = 0x03;
    constexpr std::uint32_t red = 0xFFFF0000u, green = 0xFF00FF00u;
    constexpr int width = 480, height = 320;
    std::vector<std::uint32_t> pixels(width * height);

    SDL_Surface* surface = SDL_CreateRGBSurfaceWithFormat(0, width, height, 32,
                                                           SDL_PIXELFORMAT_ARGB8888);
    assert(surface);
    SDL_Renderer* renderer = SDL_CreateSoftwareRenderer(surface);
    assert(renderer);
    Bof1rRecompMenu menu;
    menu.rom = art.data();
    menu.region = 1;
    menu.row = 1;

    auto key = [&](SDL_Scancode scancode, bool repeat = false) {
        SDL_Event event{};
        event.type = SDL_KEYDOWN;
        event.key.state = SDL_PRESSED;
        event.key.repeat = repeat;
        event.key.keysym.scancode = scancode;
        assert(SDL_PushEvent(&event) == 1);
        assert(!window.pump().quit);
    };
    auto expect = [&](int multiplier, bool fullscreen = false) {
        assert(window.bof1r_menu_fast_forward_multiplier() == multiplier);
        menu.fast_forward_multiplier = multiplier;
        assert(SDL_SetRenderDrawColor(renderer, 0, 0, 0, 255) == 0);
        assert(SDL_RenderClear(renderer) == 0);
        menu.render(renderer, 0, 0, width, height, false, fullscreen, 0, 2,
                    gbarecomp::Bof1rDisplayFilter::Off);
        assert(SDL_RenderReadPixels(renderer, nullptr, SDL_PIXELFORMAT_ARGB8888,
                                    pixels.data(), width * sizeof(pixels.front())) == 0);
        const auto has = [&](std::uint32_t color) {
            return std::find(pixels.begin(), pixels.end(), color) != pixels.end();
        };
        assert(has(red) == (multiplier == 2));
        assert(has(green) == (multiplier == 4));
    };

    key(SDL_SCANCODE_F1);
    assert(window.bof1r_menu_open());
    expect(1);
    key(SDL_SCANCODE_RETURN);
    expect(2);
    key(SDL_SCANCODE_RETURN, true);
    expect(2);
    key(SDL_SCANCODE_RIGHT);
    expect(4, true);
    key(SDL_SCANCODE_ESCAPE);
    assert(!window.bof1r_menu_open());
    assert(window.bof1r_menu_fast_forward_multiplier() == 4);
    key(SDL_SCANCODE_F1);
    assert(window.bof1r_menu_open());
    key(SDL_SCANCODE_RETURN);
    expect(1, true);
    key(SDL_SCANCODE_LEFT);
    expect(4);
    key(SDL_SCANCODE_LEFT);
    expect(2);
    key(SDL_SCANCODE_LEFT);
    expect(1);

    menu.reset_textures();
    SDL_DestroyRenderer(renderer);
    SDL_FreeSurface(surface);
    std::puts("PASS: Fast Forward cycle, repeat guard and live rendered digits");
}
