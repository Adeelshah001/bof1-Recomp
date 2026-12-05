#undef NDEBUG
#define SDL_MAIN_HANDLED
#include "bof1r_recomp_menu.h"
#include "host_window.h"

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

    // Paint one distinct pixel for each speed digit in otherwise blank synthetic art.
    const auto& eu = Bof1rRecompMenu::assets[1];
    art[eu.font + 2 * 32] = 1;
    art[eu.font + 4 * 32] = 2;
    art[eu.fontpal + 2] = 31;
    art[eu.fontpal + 4] = 0xE0;
    art[eu.fontpal + 5] = 0x03;
    constexpr std::uint32_t black = 0xFF000000u, red = 0xFFFF0000u, green = 0xFF00FF00u;

    SDL_Surface* surface = SDL_CreateRGBSurfaceWithFormat(0, 240, 160, 32, SDL_PIXELFORMAT_ARGB8888);
    assert(surface);
    SDL_Renderer* renderer = SDL_CreateSoftwareRenderer(surface);
    assert(renderer);
    Bof1rRecompMenu menu;
    menu.rom = art.data();
    menu.region = 1;
    menu.row = 1;
    const SDL_Rect digit{(240 - menu.width) / 2 + menu.width - 24,
                         (160 - menu.height) / 2 + 40, 1, 1};

    auto key = [&](SDL_Scancode scancode, bool repeat = false) {
        SDL_Event event{};
        event.type = SDL_KEYDOWN;
        event.key.state = SDL_PRESSED;
        event.key.repeat = repeat;
        event.key.keysym.scancode = scancode;
        assert(SDL_PushEvent(&event) == 1);
        assert(!window.pump().quit);
    };
    auto expect = [&](int multiplier, std::uint32_t color) {
        assert(window.bof1r_menu_fast_forward_multiplier() == multiplier);
        menu.fast_forward_multiplier = multiplier;
        assert(SDL_SetRenderDrawColor(renderer, 0, 0, 0, 255) == 0);
        assert(SDL_RenderClear(renderer) == 0);
        menu.render(renderer, 0, 0, 240, 160, false);
        std::uint32_t pixel = 0;
        assert(SDL_RenderReadPixels(renderer, &digit, SDL_PIXELFORMAT_ARGB8888,
                                    &pixel, sizeof(pixel)) == 0);
        assert(pixel == color);
    };

    key(SDL_SCANCODE_F1);
    assert(window.bof1r_menu_open());
    expect(1, black);
    key(SDL_SCANCODE_RETURN);
    expect(2, red);
    key(SDL_SCANCODE_RETURN, true);
    expect(2, red);
    key(SDL_SCANCODE_RIGHT);
    expect(4, green);
    key(SDL_SCANCODE_ESCAPE);
    assert(!window.bof1r_menu_open());
    assert(window.bof1r_menu_fast_forward_multiplier() == 4);
    key(SDL_SCANCODE_F1);
    assert(window.bof1r_menu_open());
    key(SDL_SCANCODE_RETURN);
    expect(1, black);
    key(SDL_SCANCODE_LEFT);
    expect(4, green);
    key(SDL_SCANCODE_LEFT);
    expect(2, red);
    key(SDL_SCANCODE_LEFT);
    expect(1, black);

    menu.reset_textures();
    SDL_DestroyRenderer(renderer);
    SDL_FreeSurface(surface);
    std::puts("PASS: Fast Forward keyboard cycle, repeat guard and rendered speed labels");
}
