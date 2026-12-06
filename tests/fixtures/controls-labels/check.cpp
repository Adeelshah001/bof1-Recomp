// Asset-free: c++ -std=c++20 $(pkg-config --cflags sdl2) -I<prepared>/gbarecomp/src/runtime check.cpp -o check
#include "bof1r_recomp_menu.h"

using Menu = Bof1rRecompMenu;
using Family = Menu::PadFamily;
using namespace std::literals;

static_assert(Menu::copy[3].update == U"こうしんをチェック");
static_assert([] {
    constexpr std::u32string_view native_order = U"ヮァィゥェォ";
    for (std::size_t i = 0; i < native_order.size(); ++i)
        if (Menu::glyph_index(native_order[i], 2) != 0xAB + int(i)) return false;
    return true;
}());

constexpr std::string_view name(Family family, int button, bool positional_faces = false) {
    return Menu::pad_binding_ascii(button + 1, family, positional_faces);
}
constexpr std::array<SDL_GameControllerButton, 4> faces{
    SDL_CONTROLLER_BUTTON_A, SDL_CONTROLLER_BUTTON_B, SDL_CONTROLLER_BUTTON_X, SDL_CONTROLLER_BUTTON_Y,
};
static_assert([] {
    for (auto [family, labels] : {
        std::pair{Family::generic, std::array{"A"sv, "B"sv, "X"sv, "Y"sv}},
        std::pair{Family::xbox_one, std::array{"A"sv, "B"sv, "X"sv, "Y"sv}},
        std::pair{Family::nintendo, std::array{"A"sv, "B"sv, "X"sv, "Y"sv}},
        std::pair{Family::ps3, std::array{"CROSS"sv, "CIRCLE"sv, "SQUARE"sv, "TRIANGLE"sv}},
        std::pair{Family::ps4, std::array{"CROSS"sv, "CIRCLE"sv, "SQUARE"sv, "TRIANGLE"sv}},
        std::pair{Family::ps5, std::array{"CROSS"sv, "CIRCLE"sv, "SQUARE"sv, "TRIANGLE"sv}},
    }) {
        for (std::size_t i = 0; i < faces.size(); ++i)
            if (name(family, faces[i]) != labels[i]) return false;
        for (int binding = 0; binding <= 112; ++binding) {
            auto label = Menu::pad_binding_ascii(binding, family, false);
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
static_assert(name(Family::xbox_one, SDL_CONTROLLER_BUTTON_BACK) == "VIEW"sv);
static_assert([] {
    constexpr std::array positional{"B"sv, "A"sv, "Y"sv, "X"sv};
    for (std::size_t i = 0; i < faces.size(); ++i)
        if (name(Family::nintendo, faces[i], true) != positional[i]) return false;
    for (const bool mode : {false, true}) {
        if (name(Family::nintendo, SDL_CONTROLLER_BUTTON_LEFTSHOULDER, mode) != "L" ||
            name(Family::nintendo, SDL_CONTROLLER_BUTTON_RIGHTSHOULDER, mode) != "R" ||
            name(Family::nintendo, SDL_CONTROLLER_BUTTON_BACK, mode) != "MINUS" ||
            name(Family::nintendo, SDL_CONTROLLER_BUTTON_START, mode) != "PLUS" ||
            std::string_view(Menu::pad_binding_ascii(100 + SDL_CONTROLLER_AXIS_TRIGGERLEFT * 2 + 1,
                                                     Family::nintendo, mode)) != "ZL" ||
            std::string_view(Menu::pad_binding_ascii(100 + SDL_CONTROLLER_AXIS_TRIGGERRIGHT * 2 + 1,
                                                     Family::nintendo, mode)) != "ZR") return false;
    }
    return true;
}());
static_assert(nullptr == Menu::pad_binding_ascii(0, Family::nintendo, true));
static_assert(nullptr == Menu::pad_binding_ascii(-1, Family::ps5, false));
static_assert(nullptr == Menu::pad_binding_ascii(2000, Family::xbox_one, false));

int main() {}
