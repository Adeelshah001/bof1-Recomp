// Asset-free: c++ -std=c++20 $(pkg-config --cflags sdl2) -I<prepared>/gbarecomp/src/runtime check.cpp -o check
#include "bof1r_recomp_menu.h"

using Menu = Bof1rRecompMenu;
using Family = Menu::PadFamily;
using namespace std::literals;

constexpr std::string_view name(Family family, int button) {
    return Menu::pad_binding_ascii(button + 1, family);
}
constexpr std::array<SDL_GameControllerButton, 4> faces{
    SDL_CONTROLLER_BUTTON_A, SDL_CONTROLLER_BUTTON_B, SDL_CONTROLLER_BUTTON_X, SDL_CONTROLLER_BUTTON_Y,
};
static_assert([] {
    for (auto [family, labels] : {
        std::pair{Family::generic, std::array{"A"sv, "B"sv, "X"sv, "Y"sv}},
        std::pair{Family::xbox_one, std::array{"A"sv, "B"sv, "X"sv, "Y"sv}},
        std::pair{Family::nintendo, std::array{"B"sv, "A"sv, "Y"sv, "X"sv}},
        std::pair{Family::ps3, std::array{"CROSS"sv, "CIRCLE"sv, "SQUARE"sv, "TRIANGLE"sv}},
        std::pair{Family::ps4, std::array{"CROSS"sv, "CIRCLE"sv, "SQUARE"sv, "TRIANGLE"sv}},
        std::pair{Family::ps5, std::array{"CROSS"sv, "CIRCLE"sv, "SQUARE"sv, "TRIANGLE"sv}},
    }) {
        for (std::size_t i = 0; i < faces.size(); ++i)
            if (name(family, faces[i]) != labels[i]) return false;
        for (int binding = 0; binding <= 112; ++binding) {
            auto label = Menu::pad_binding_ascii(binding, family);
            if (!label) continue;
            if (std::string_view(label).size() > 10) return false; // Never touches an alias marker.
            for (char c : std::string_view(label))
                if (c != ' ' && (Menu::glyph_index(c, 0) < 0 || Menu::glyph_index(c, 2) < 0)) return false;
        }
    }
    return true;
}());
static_assert(name(Family::ps5, SDL_CONTROLLER_BUTTON_START) == "OPTIONS"sv);
static_assert(name(Family::ps5, SDL_CONTROLLER_BUTTON_BACK) == "CREATE"sv);
static_assert(name(Family::ps4, SDL_CONTROLLER_BUTTON_BACK) == "SHARE"sv);
static_assert(name(Family::ps3, SDL_CONTROLLER_BUTTON_BACK) == "SELECT"sv);
static_assert(name(Family::nintendo, SDL_CONTROLLER_BUTTON_START) == "PLUS"sv);
static_assert(name(Family::xbox_one, SDL_CONTROLLER_BUTTON_BACK) == "VIEW"sv);
static_assert("ZR"sv == Menu::pad_binding_ascii(100 + SDL_CONTROLLER_AXIS_TRIGGERRIGHT * 2 + 1, Family::nintendo));
static_assert(nullptr == Menu::pad_binding_ascii(0, Family::nintendo));
static_assert(nullptr == Menu::pad_binding_ascii(-1, Family::ps5));
static_assert(nullptr == Menu::pad_binding_ascii(2000, Family::xbox_one));

int main() {}
