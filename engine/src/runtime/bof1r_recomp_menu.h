// BOF1R host overlay. Graphics are decoded from the installed, checked ROM;
// offsets verified against native file-select VRAM, palettes and OAM.
#pragma once
#include <SDL.h>
#include <algorithm>
#include <array>
#include <cstdint>
#include <string>
#include <string_view>
#include "presentation_layout.h"
#include "bof1r_display_filter.h"

struct Bof1rRecompMenu {
    static constexpr int width = 160, height = 136, visible_rows = 5;
    static constexpr int fullscreen_row = 6;
    static constexpr int resolution_row = 7;
    static constexpr int filter_row = 8;
    static constexpr int vsync_row = 9;
    static constexpr std::array<int, 10> main_order{
        0, fullscreen_row, resolution_row, filter_row, vsync_row, 1, 2, 3, 4, 5};
    struct Art {
        std::size_t frame, cursor, bgpal, objpal, font, fontpal;
    };
    static constexpr Art assets[] = {
        {0x23F688, 0x14B9B0, 0x14BA34, 0x14BAF4, 0x231668, 0x14B9D4},
    };
    using Label = std::u32string_view;
    struct Copy {
        Label menu, wide, faster, preview, save, on, off,
            controls, reset, press, none, quit, confirm_quit, yes, no, keyboard, controller, press_key, fullscreen,
            share_binding, clear_key, clear_pad,
            resolution, scale_auto, filter, scanlines, bilinear, vsync;
    };
    static constexpr Copy copy[] = {
        {U"Recomp Menu", U"Widescreen", U"Fast forward", U"Regional Preview",
         U"Save in game first",
         U"On", U"Off", U"Controls", U"Reset defaults", U"Press a button", U"None",
         U"Quit Game", U"Confirm to quit", U"Yes", U"No", U"Keyboard", U"Controller", U"Press a key", U"Fullscreen",
         U"Share binding", U"DEL clears", U"Y clears",
         U"Resolution", U"Auto", U"Filter", U"Scanlines", U"Bilinear", U"VSync"},
    };

    static constexpr int glyph_index(char32_t c, int region) {
        if (c >= U'0' && c <= U'9') return c - U'0';
        if (c >= U'A' && c <= U'Z') return 0x0A + c - U'A';
        if (region != 2 && c >= U'a' && c <= U'z') return 0x28 + c - U'a';
        // Logical character codes from the verified native font inventories.
        if (region == 1) {
            constexpr Label accents = U"\u00c6\u00e6\u00e0\u00e2\u00e7\u00e8\u00e9\u00ea\u00eb\u00ee\u00ef\u00f4\u00f9\u00fb\u00e4\u00f6\u00fc\u00df\u00c4\u00d6\u00dc";
            if (const auto at = accents.find(c); at != Label::npos)
                return 0x69 - 0x20 + int(at);
        }
        if (region == 2) {
            if (c == U'\u30fc') return 0xF0 - 0x20;
            constexpr Label kana =
                U"\u3042\u3044\u3046\u3048\u304a\u304b\u304d\u304f\u3051\u3053\u3055\u3057\u3059\u305b\u305d\u305f\u3061\u3064\u3066\u3068\u306a\u306b\u306c\u306d\u306e"
                U"\u306f\u3072\u3075\u3078\u307b\u307e\u307f\u3080\u3081\u3082\u3084\u3086\u3088\u3089\u308a\u308b\u308c\u308d\u308f\u3092\u3093\u3083\u3085\u3087\u3063"
                U"\u3041\u3043\u3045\u3047\u3049\u308e\u304c\u304e\u3050\u3052\u3054\u3056\u3058\u305a\u305c\u305e\u3060\u3062\u3065\u3067\u3069\u3070\u3073\u3076\u3079\u307c\u3071\u3074\u3077\u307a\u307d";
            const bool katakana = c >= U'\u30a1' && c <= U'\u30f4';
            if (const auto at = kana.find(katakana ? c - 0x60 : c); at != Label::npos)
                return (katakana ? 0x99 : 0x48) - 0x20 + int(at);
        }
        return -1;
    }

    // Small 3-by-5 footer glyphs preserve thin strokes at native GBA size.
    static constexpr std::uint16_t tiny(char c) {
        constexpr std::uint16_t digits[] = {
            0b111101101101111, 0b010110010010111, 0b111001111100111,
            0b111001111001111, 0b101101111001001, 0b111100111001111,
            0b111100111101111, 0b111001001001001, 0b111101111101111,
            0b111101111001111,
        };
        if (c >= '0' && c <= '9') return digits[c - '0'];
        return c == '.' ? 0b010 : c == 'v' ? 0b000101101101010 : 0;
    }

    int region = 0;
    std::string_view version;
    const std::uint8_t* rom = nullptr; // Owned by run_game for the window lifetime.
    SDL_Texture* panel = nullptr;
    SDL_Texture* foreground = nullptr;
    bool open = false, l2 = false, focused = true, blocked_rewind = false,
         blocked_fast_forward = false;
    int fast_forward_multiplier = 1;
    static constexpr Label fast_forward_2x = U"2X", fast_forward_4x = U"4X";
    static constexpr int next_fast_forward_multiplier(int multiplier, bool backwards) {
        if (backwards) return multiplier == 1 ? 4 : multiplier / 2;
        return multiplier == 4 ? 1 : multiplier * 2;
    }
    std::uint16_t blocked_keys = 0;
    int row = 0, main_scroll = 0;
    bool controls_page = false;
    bool quit_page = false;
    int quit_row = 1; // Quit confirmation selection: 0 = Yes, 1 = No (safe default).
    int controls_row = 0, controls_scroll = 0, capture_bit = -1;
    bool controls_keyboard = true, controls_alt = false;
    int alias_target = 0, alias_candidate = 0;
    bool alias_keyboard = true, alias_yes = false;
    unsigned alias_mask = 0, visible_aliases = 0;
    bool can_display_options = false;
    std::array<int, 6> drawn_display{-1, -1, -1, -1, -1, -1};

    std::array<int, 10> bind_show{}, drawn_binds{};
    std::int64_t drawn_state = -1;

    // Host binding code -> ROM-glyph-safe name token (all caps/digits/spaces,
    // so it renders in every region). Codes are SDL game-controller buttons
    // + 1, or 100 + axis * 2 + positive for axes. Returns nullptr for 0
    // (unbound) and out-of-range codes; the caller falls back to the
    // localized `none` label.
    static const char* pad_binding_ascii(int binding) {
        if (binding <= 0) return nullptr;
        if (binding < 100) {
            static constexpr const char* buttons[] = {
                "A", "B", "X", "Y", "BACK", "GUIDE", "START", "L3", "R3",
                "LB", "RB", "UP", "DOWN", "LEFT", "RIGHT",
            };
            return binding - 1 < 15 ? buttons[binding - 1] : nullptr;
        }
        const int enc = binding - 100;
        const int axis = enc / 2;
        const bool positive = enc & 1;
        switch (axis) {
            case 0: return positive ? "LS RIGHT" : "LS LEFT";
            case 1: return positive ? "LS DOWN" : "LS UP";
            case 2: return positive ? "RS RIGHT" : "RS LEFT";
            case 3: return positive ? "RS DOWN" : "RS UP";
            case 4: return "LT";
            case 5: return "RT";
            default: return nullptr;
        }
    }

    static std::string key_binding_ascii(int binding) {
        const auto sc = static_cast<SDL_Scancode>(binding);
        switch (sc) {
            case SDL_SCANCODE_UNKNOWN: return {};
            case SDL_SCANCODE_LSHIFT: return "L SHIFT";
            case SDL_SCANCODE_RSHIFT: return "R SHIFT";
            case SDL_SCANCODE_LCTRL: return "L CTRL";
            case SDL_SCANCODE_RCTRL: return "R CTRL";
            case SDL_SCANCODE_LALT: return "L ALT";
            case SDL_SCANCODE_RALT: return "R ALT";
            case SDL_SCANCODE_LEFTBRACKET: return "L BRACKET";
            case SDL_SCANCODE_RIGHTBRACKET: return "R BRACKET";
            case SDL_SCANCODE_BACKSLASH: return "BACKSLASH";
            case SDL_SCANCODE_APOSTROPHE: return "APOSTROPHE";
            case SDL_SCANCODE_SEMICOLON: return "SEMICOLON";
            case SDL_SCANCODE_GRAVE: return "GRAVE";
            case SDL_SCANCODE_PERIOD: return "PERIOD";
            case SDL_SCANCODE_COMMA: return "COMMA";
            case SDL_SCANCODE_SLASH: return "SLASH";
            case SDL_SCANCODE_MINUS: return "MINUS";
            case SDL_SCANCODE_EQUALS: return "EQUALS";
            default: break;
        }
        std::string name;
        for (const char ch : std::string_view(SDL_GetScancodeName(sc))) {
            if (name.size() >= 10) break;
            if (ch >= 'a' && ch <= 'z') name += static_cast<char>(ch - 'a' + 'A');
            else if ((ch >= 'A' && ch <= 'Z') || (ch >= '0' && ch <= '9') || ch == ' ') name += ch;
        }
        return name.empty() ? "KEY " + std::to_string(binding) : name;
    }

    void reset_textures() {
        if (panel) SDL_DestroyTexture(panel);
        if (foreground) SDL_DestroyTexture(foreground);
        panel = foreground = nullptr;
        drawn_state = -1;
    }

    bool option_present(int id) const {
#if defined(__ANDROID__) || defined(GBARECOMP_WEB_HOST)
        if (id == fullscreen_row) return false;
#endif
        if (id == resolution_row || id == filter_row || id == vsync_row)
            return can_display_options;
        // Row IDs 2 and 3 were Language and Check for Update, removed in v1.
        return id != 2 && id != 3;
    }

    void move_option(bool up) {
        const int count = static_cast<int>(main_order.size());
        int index = static_cast<int>(std::find(main_order.begin(), main_order.end(), row) - main_order.begin());
        do {
            index = (index + (up ? count - 1 : 1)) % count;
            row = main_order[index];
        } while (!option_present(row) || (row == 0 && region != 0));
    }

    void render(SDL_Renderer* renderer, int x, int y, int w, int h, bool wide,
                bool fullscreen_is_on, int selected_scale, int effective_scale,
                gbarecomp::Bof1rDisplayFilter display_filter, bool vsync_is_on) {
        if (!rom || w <= 0 || h <= 0) return;
        auto ensure_texture = [renderer](SDL_Texture*& texture) {
            if (!texture) {
                texture = SDL_CreateTexture(renderer, SDL_PIXELFORMAT_ARGB8888,
                                            SDL_TEXTUREACCESS_STREAMING, width, height);
                if (texture) SDL_SetTextureScaleMode(texture, SDL_ScaleModeNearest);
            }
            return texture != nullptr;
        };
        if (!ensure_texture(panel) || !ensure_texture(foreground)) return;
        const auto& art = assets[region];
        // Row/scale/filter live in display_state below (row IDs exceed 3 bits).
        const std::int64_t state = (int(wide) << 3) |
                                  (int(controls_page) << 12) | (controls_row << 13) |
                                  (controls_scroll << 17) | ((capture_bit + 1) << 20) |
                                  (std::int64_t{controls_keyboard && controls_page} << 24) |
                                  (std::int64_t{quit_page} << 32) |
                                  (std::int64_t{quit_row} << 33) |
                                  (std::int64_t{fullscreen_is_on} << 34) |
                                  (std::int64_t{controls_page && controls_alt} << 36) |
                                  (std::int64_t{alias_mask != 0 && alias_yes} << 37) |
                                  (std::int64_t{alias_mask} << 38) |
                                  (std::int64_t{controls_page ? visible_aliases : 0} << 48);
        const std::array display_state{row, selected_scale, effective_scale,
                                       static_cast<int>(display_filter), fast_forward_multiplier,
                                       int(vsync_is_on)};
        if (drawn_state != state || drawn_display != display_state ||
            (controls_page && drawn_binds != bind_show)) {
            std::array<std::uint32_t, width * height> pixels{};
            auto tile = [&](int tx, int ty, std::size_t source, std::size_t palette) {
                for (int iy = 0; iy < 8; ++iy) {
                    for (int ix = 0; ix < 8; ++ix) {
                        const auto byte = rom[source + iy * 4 + ix / 2];
                        const int index = (byte >> (4 * (ix & 1))) & 15;
                        if (!index) continue;
                        const auto* p = rom + palette + index * 2;
                        const unsigned color = p[0] | (static_cast<unsigned>(p[1]) << 8);
                        auto expand = [](unsigned v) { return (v << 3) | (v >> 2); };
                        pixels[(ty + iy) * width + tx + ix] =
                            0xFF000000u | (expand(color & 31) << 16) |
                            (expand((color >> 5) & 31) << 8) | expand((color >> 10) & 31);
                    }
                }
            };
            for (int iy = 0; iy < height / 8; ++iy)
                for (int ix = 0; ix < width / 8; ++ix) {
                    const int sx = ix == 0 ? 0 : ix == width / 8 - 1 ? 2 : 1;
                    const int sy = iy == 0 ? 0 : iy == height / 8 - 1 ? 2 : 1;
                    tile(ix * 8, iy * 8, art.frame + (sy * 3 + sx) * 32, art.bgpal);
                }
            if (drawn_state < 0 && SDL_UpdateTexture(panel, nullptr, pixels.data(), width * 4) != 0)
                return;
            pixels.fill(0);
            // Keep original action IDs. Only enabled options take up display rows.
            std::array<int, main_order.size()> slots{};
            int count = 0, selected = 0;
            for (const int id : main_order) {
                if (!option_present(id)) {
                    slots[id] = -1;
                    continue;
                }
                if (id == row) selected = count;
                slots[id] = count++;
            }
            main_scroll = std::clamp(main_scroll, std::max(0, selected - visible_rows + 1),
                                     std::min(selected, std::max(0, count - visible_rows)));
            const int highlight = controls_page ? 24 + (controls_row - controls_scroll) * 16
                                              : quit_page ? (quit_row ? 80 : 64)
                                              : 24 + (selected - main_scroll) * 16;
            for (int ix = 8; ix < width - 8; ix += 8) {
                const int cursor_y = alias_mask ? (alias_yes ? 80 : 96) : highlight;
                tile(ix, cursor_y, art.cursor, art.objpal);
                tile(ix, cursor_y + 8, art.cursor + 4, art.objpal);
            }
            const auto& labels = copy[0];
            auto text = [&](int tx, int ty, Label label) {
                for (char32_t c : label) {
                    if (tx + 8 > width - 8) break;
                    const int glyph = glyph_index(c, region);
                    if (glyph >= 0) {
                        const auto at = art.font + ((glyph & 31) + (glyph / 32) * 64) * 32;
                        tile(tx, ty, at, art.fontpal);
                        tile(tx, ty + 8, at + 0x400, art.fontpal);
                    } else if (c == U'>' || c == U'<') {
                        for (int dy = -3; dy <= 3; ++dy) {
                            const int inset = dy < 0 ? -dy : dy;
                            const int x = c == U'>' ? 5 - inset : 2 + inset;
                            pixels[(ty + 8 + dy) * width + tx + x] = 0xFFFFFFFFu;
                        }
                    }
                    tx += 8;
                }
            };
            auto text_ascii = [&](int tx, int ty, std::string_view label) {
                for (char ch : label) {
                    if (tx + 8 > width - 8) break;
                    const int glyph = glyph_index(char32_t(static_cast<unsigned char>(ch)), region);
                    if (glyph >= 0) {
                        const auto at = art.font + ((glyph & 31) + (glyph / 32) * 64) * 32;
                        tile(tx, ty, at, art.fontpal);
                        tile(tx, ty + 8, at + 0x400, art.fontpal);
                    }
                    tx += 8;
                }
            };
            auto centered = [&](int y, Label label) {
                text((width - static_cast<int>(label.size()) * 8) / 2, y, label);
            };
            auto right = [&](int y, Label label) {
                text(width - 8 - static_cast<int>(label.size()) * 8, y, label);
            };
            auto right_ascii = [&](int y, std::string_view label) {
                text_ascii(width - 8 - static_cast<int>(label.size()) * 8, y, label);
            };
            if (quit_page) {
                centered(8, labels.quit);
                text(8, 24, labels.confirm_quit);
                text(8, 40, labels.save);
                text(8, 64, labels.yes);
                text(8, 80, labels.no);
            } else if (controls_page) {
                if (alias_mask) {
                    centered(8, labels.share_binding);
                } else if (capture_bit >= 0) {
                    centered(8, controls_keyboard ? labels.press_key : labels.press);
                } else {
                    centered(8, controls_keyboard ? labels.keyboard : labels.controller);
                    text_ascii(width - 26, 8, controls_alt ? "2" : "1");
                    for (int dx = 0; dx < 3; ++dx) {
                        for (int dy = -dx; dy <= dx; ++dy) {
                            pixels[(15 + dy) * width + width - 33 + dx] = 0xFFFFFFFFu;
                            pixels[(15 + dy) * width + width - 9 - dx] = 0xFFFFFFFFu;
                        }
                    }
                    right(104, controls_keyboard ? labels.clear_key : labels.clear_pad);
                }
                // GBA button labels in bit order 0..9, then the reset row.
                static constexpr const char* button_labels[] = {
                    "A", "B", "SELECT", "START", "RIGHT", "LEFT", "UP", "DOWN", "R", "L",
                };
                for (int i = 0; i < visible_rows; ++i) {
                    const int entry = controls_scroll + i;
                    if (entry > 10 || alias_mask) break;
                    const int y = 24 + i * 16;
                    if (entry < 10) {
                        text_ascii(8, y, button_labels[entry]);
                        if (visible_aliases & (1u << entry)) {
                            // A small plus marks actions sharing the displayed input.
                            for (int d = -2; d <= 2; ++d) {
                                pixels[(y + 7) * width + 61 + d] = 0xFFFFFFFFu;
                                pixels[(y + 7 + d) * width + 61] = 0xFFFFFFFFu;
                            }
                        }
                        if (controls_keyboard) {
                            const auto name = key_binding_ascii(bind_show[entry]);
                            if (name.empty()) right(y, labels.none);
                            else right_ascii(y, name);
                        } else if (const char* name = pad_binding_ascii(bind_show[entry])) {
                            right_ascii(y, name);
                        } else if (bind_show[entry] > 0 && bind_show[entry] <= SDL_CONTROLLER_BUTTON_MAX) {
                            right_ascii(y, "BUTTON " + std::to_string(bind_show[entry]));
                        } else {
                            right(y, labels.none);
                        }
                    } else {
                        text(8, y, labels.reset);
                    }
                }
                if (alias_mask) {
                    int tx = 8, ty = 24;
                    for (int bit = 0; bit < 10; ++bit) {
                        if (!(alias_mask & (1u << bit))) continue;
                        const std::string_view name = button_labels[bit];
                        const int size = static_cast<int>(name.size()) * 8;
                        if (tx + size > width - 8) { tx = 8; ty += 16; }
                        text_ascii(tx, ty, name);
                        tx += size + 8;
                    }
                    text(8, 80, labels.yes);
                    text(8, 96, labels.no);
                }
            } else {
                centered(8, labels.menu);
                const std::array names{region == 0 ? labels.wide : labels.preview,
                    labels.faster, Label{}, Label{}, labels.controls,
                    labels.quit, labels.fullscreen, labels.resolution, labels.filter,
                    labels.vsync};
                constexpr std::array<Bof1rRecompMenu::Label, gbarecomp::kBof1rMaximumOutputScale + 1> factors{
                    U"<1X", U"1X", U"2X", U"3X", U"4X", U"5X", U"6X", U"7X", U"8X", U"9X", U"10X"};
                std::u32string scale;
                if (selected_scale > 0) {
                    scale = factors[selected_scale];
                    if (effective_scale != selected_scale) {
                        scale += U'>';
                        scale += factors[effective_scale];
                    }
                }
                const std::array values{region == 0 ? (wide ? labels.on : labels.off) : Label{},
                    fast_forward_multiplier == 1 ? labels.off :
                    fast_forward_multiplier == 2 ? fast_forward_2x : fast_forward_4x, Label{},
                    Label{}, Label{}, Label{}, fullscreen_is_on ? labels.on : labels.off,
                    selected_scale ? Label{scale} : labels.scale_auto,
                    display_filter == gbarecomp::Bof1rDisplayFilter::Scanlines ? labels.scanlines :
                    display_filter == gbarecomp::Bof1rDisplayFilter::Bilinear ? labels.bilinear : labels.off,
                    vsync_is_on ? labels.on : labels.off};
                for (std::size_t id = 0; id < slots.size(); ++id) {
                    const int line = slots[id] - main_scroll;
                    if (line < 0 || line >= visible_rows) continue;
                    const int at = 24 + line * 16;
                    text(8, at, names[id]);
                    right(at, values[id]);
                }
            }
            if (!quit_page && !alias_mask) {
                auto arrow = [&](int y, bool up) {
                    for (int k = 0; k < 3; ++k) {
                        const int half = up ? k : 2 - k;
                        for (int dx = -half; dx <= half; ++dx)
                            pixels[(y + k) * width + width - 5 + dx] = 0xFFFFFFFFu;
                    }
                };
                const int first = controls_page ? controls_scroll : main_scroll;
                const int total = controls_page ? 11 : count;
                if (first > 0) arrow(24, true);
                if (first + visible_rows < total) arrow(24 + visible_rows * 16 - 3, false);
            }
            int tx = 8;
            for (char c : version) {
                if (tx + 3 > width - 8) break;
                auto glyph = tiny(c);
                for (int py = 0; py < 5; ++py)
                    for (int px = 0; px < 3; ++px)
                        if (glyph & (1 << (14 - py * 3 - px)))
                            pixels[(height - 13 + py) * width + tx + px] = 0xFFFFFFFFu;
                tx += 4;
            }
            if (SDL_UpdateTexture(foreground, nullptr, pixels.data(), width * 4) != 0) return;
            drawn_state = state;
            drawn_display = display_state;
            drawn_binds = bind_show;
        }
        // Reserve at most 5% on each side of the visible guest area.
        const int mx = w / 20, my = h / 20;
        const SDL_Rect frame{x + mx, y + my, w - 2 * mx, h - 2 * my};
        const int edge = std::min({std::max(1, h / 20), frame.w / 2, frame.h / 2});
        const int sx[] = {0, 8, width - 8, width}, sy[] = {0, 8, height - 8, height};
        const int dx[] = {frame.x, frame.x + edge, frame.x + frame.w - edge, frame.x + frame.w};
        const int dy[] = {frame.y, frame.y + edge, frame.y + frame.h - edge, frame.y + frame.h};

        // Scale the frame independently: maintain square corners and native
        // square glyphs instead of horizontally stretching them in widescreen.
        SDL_SetTextureBlendMode(panel, SDL_BLENDMODE_BLEND);
        for (int row = 0; row < 3; ++row)
            for (int col = 0; col < 3; ++col) {
                const SDL_Rect src{sx[col], sy[row], sx[col + 1] - sx[col], sy[row + 1] - sy[row]};
                const SDL_Rect dst{dx[col], dy[row], dx[col + 1] - dx[col], dy[row + 1] - dy[row]};
                if (dst.w > 0 && dst.h > 0) SDL_RenderCopy(renderer, panel, &src, &dst);
            }
        const int inside = std::max(1, frame.w - 2 * edge);
        const int dh = std::max(1, std::min(h * height / 160, inside * height / width));
        const int dw = std::max(1, dh * width / height);
        const SDL_Rect target{x + (w - dw) / 2, y + (h - dh) / 2, dw, dh};
        SDL_SetTextureBlendMode(foreground, SDL_BLENDMODE_BLEND);
        SDL_RenderCopy(renderer, foreground, nullptr, &target);
    }
};


// Catch clipped translations and unsupported ROM glyphs on every host build.
static_assert([] {
    using Menu = Bof1rRecompMenu;
    for (bool backwards : {false, true}) {
        int speed = Menu::next_fast_forward_multiplier(1, backwards);
        if (speed != (backwards ? 4 : 2)) return false;
        speed = Menu::next_fast_forward_multiplier(speed, backwards);
        if (speed != (backwards ? 2 : 4) || Menu::next_fast_forward_multiplier(speed, backwards) != 1)
            return false;
    }
    for (auto label : {Menu::fast_forward_2x, Menu::fast_forward_4x})
        for (int region = 0; region < 3; ++region)
            for (auto c : label)
                if (Menu::glyph_index(c, region) < 0) return false;
    const auto& labels = Menu::copy[0];
    const auto strings = std::array{labels.menu, labels.wide, labels.faster,
        labels.preview, labels.save,
        labels.on, labels.off, labels.controls,
        labels.reset, labels.press, labels.none, labels.quit, labels.confirm_quit,
        labels.yes, labels.no, labels.keyboard, labels.controller, labels.press_key, labels.fullscreen,
        labels.share_binding, labels.clear_key, labels.clear_pad,
        labels.resolution, labels.scale_auto,
        labels.filter, labels.scanlines, labels.bilinear, labels.vsync};
    for (auto label : strings) {
        if (label.size() > Menu::width / 8 - 2) return false;
        for (auto c : label) {
            if (c == U' ') continue;
            if (Menu::glyph_index(c, 1) < 0) return false;
            if (Menu::glyph_index(c, 0) < 0) return false;
        }
    }
    const auto toggle_size = std::max(labels.on.size(), labels.off.size());
    const auto speed_width = std::max({labels.off.size(), Menu::fast_forward_2x.size(),
                                       Menu::fast_forward_4x.size()});
    if (labels.faster.size() + speed_width > 17 || labels.fullscreen.size() + toggle_size > 17 ||
        labels.resolution.size() + std::max<std::size_t>(7, labels.scale_auto.size()) > 17 ||
        labels.filter.size() + std::max({labels.off.size(), labels.scanlines.size(), labels.bilinear.size()}) > 17 ||
        labels.vsync.size() + toggle_size > 17)
        return false;
    return true;
}());
