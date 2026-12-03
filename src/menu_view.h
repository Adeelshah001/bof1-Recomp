#pragma once
// Widescreen title screen + menu family — the screens field_view v5
// deliberately leaves boxed ("Title, menus and battles stay boxed").
//
// Both screen families draw a fixed 240x160 picture in a 256x256 map
// and load nothing beyond it, so there is no genuine wider scene to
// reveal (measured: the menu art map's columns 30-31 hold filler
// 0x3FF entries; the title map's wrap would show the art's opposite
// edge). The margins are therefore continued from the screens' own
// art, the same mirror technique as the battle fallback:
//
// - MENU family (pause menu + every sub-screen, file select, file
//   list — one shared screen system, verified by an identical IO
//   signature on every sampled screen): BG3 carries the framed
//   dragon-emblem art. Its margin columns mirror the art's own edge
//   columns (tile column mirrored back with the h-flip bit toggled),
//   so the gold border ornament continues outward. BG0/BG1 (text) and
//   BG2 (box fills) get the layers' own blank entry 0x0140 in the
//   margins (tile 320, all-zero pixels = fully transparent), so no
//   wrapped text or box edges ghost in from the opposite side.
// - TITLE (the flame title screen proper, identified by the same
//   IWRAM phase markers title_boot.h uses): BG0's flame art is
//   mirror-continued the same way; the black sky stays black because
//   the edge columns there are black.
//
// Detection is by exact IO signature + (for the title) the game's
// own phase bytes, re-checked every frame; any frame that stops
// matching drops the latch and the screen returns to the pillarbox
// policy untouched — with one exception: the title's fade-out hold
// (see title_hold), which keeps the latch while the title picture
// itself is still on screen. Kill switches: GBARECOMP_BOF1R_MENU_WIDE=0
// and GBARECOMP_BOF1R_TITLE_WIDE=0 restore today's rendering exactly.

#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <cstring>

#include "gba_bus.h"
#include "gba_ppu.h"
#include "runtime.h"
#include "runtime_bus_bridge.h"

namespace bof1r {
namespace menu_view {

constexpr std::uint16_t kMenuBlankEntry = 0x0140;  // tile 320: all-zero

inline std::uint16_t read16(const std::uint8_t* bytes, std::size_t offset) {
    return static_cast<std::uint16_t>(bytes[offset] | (bytes[offset + 1] << 8));
}

inline bool menu_enabled() {
    static const bool on = [] {
        const char* v = std::getenv("GBARECOMP_BOF1R_MENU_WIDE");
        return !v || std::strcmp(v, "0") != 0;
    }();
    return on;
}

inline bool title_enabled() {
    static const bool on = [] {
        const char* v = std::getenv("GBARECOMP_BOF1R_TITLE_WIDE");
        return !v || std::strcmp(v, "0") != 0;
    }();
    return on;
}

// Menu family IO signature, identical on every sampled screen (pause
// menu, Item/Cast/Gear/Info/Row/Swap/Opt/Save sub-screens, file
// select, file list): Mode 0, all four BGs on, BG0/BG1 text layers
// (charbase 0x8000, screenbases 0x0000/0x0800), BG2 box layer
// (screenbase 0x1000), BG3 art layer (charbase 0x4000, screenbase
// 0x1800), all 256x256, scrolls left to the provider.
inline bool menu_signature(const gbarecomp::ExtendedViewFrameInfo& frame) {
    const auto* io = frame.io;
    if (!io || frame.io_size < 0x1C) return false;
    const std::uint16_t dispcnt = read16(io, 0x00);
    if ((dispcnt & 0x07u) != 0) return false;        // Mode 0
    if (dispcnt & 0x80u) return false;               // forced blank
    if ((dispcnt & 0x0F00u) != 0x0F00u) return false;  // BG0-3 all on
    return read16(io, 0x08) == 0x0008 && read16(io, 0x0A) == 0x0108 &&
           read16(io, 0x0C) == 0x020A && read16(io, 0x0E) == 0x0306;
}

// Flame title screen: one art layer (+OBJ) plus the game's own title
// phase markers (the same conditions title_boot.h requires before
// revealing the window). The game alternates the art between BG0
// (DISPCNT 0x1100, map at VRAM 0x0000, cnt 0x0001) and BG1 (DISPCNT
// 0x1200, map at VRAM 0x0800, cnt 0x0109) — the two maps are two
// different flame frames of the same art (same fill/distinct stats,
// not byte-identical). Returns the art layer index, or -1 when this
// is not the title screen.
//
// The 0x0858 byte title_boot.h also checks is deliberately NOT part
// of this signature: the game holds it set for ~42 frames after the
// title settles (its palette fade-in tail), and gating on it made
// the margins pop in 0.7 s late, mid-fade (measured on the v0.4
// evidence clip, frames 0-6 pillarboxed inside the settled title).
inline int title_signature(gba::GbaBus* bus,
                           const gbarecomp::ExtendedViewFrameInfo& frame) {
    const auto* io = frame.io;
    if (!io || frame.io_size < 0x0C) return -1;
    const std::uint16_t dispcnt = read16(io, 0x00);
    int bg = -1;
    if (dispcnt == 0x1100 && read16(io, 0x08) == 0x0001) bg = 0;
    if (dispcnt == 0x1200 && read16(io, 0x0A) == 0x0109) bg = 1;
    if (bg < 0) return -1;
    const auto* iw = bus->iwram_ptr();
    if (!iw) return -1;
    std::uint32_t scene = 0;
    std::memcpy(&scene, iw + 0x16F0, sizeof(scene));
    if (scene != 0x080013D5 || iw[0x4861] != 6) return -1;
    if (iw[0x485A] == 1 && iw[0x485B] == 2) return bg;  // settled title
    // Intro window: same phase/subphase bytes title_boot.h reads
    // (phase at iw[0x485A], subphase at iw[0x485B]); its animation
    // window is phase 0 with subphase >= 3. Accept it under every
    // other proof above plus the input pointer title_boot.h checks,
    // so the flame intro is wide instead of snapping wide at settle.
    if (iw[0x485A] == 0 && iw[0x485B] >= 3) {
        std::uint32_t input = 0;
        std::memcpy(&input, iw + 0x16FC, sizeof(input));
        if (input == 0x08003301) return bg;
    }
    return -1;
}

enum class Mode { none, menu, title };

struct Latch {
    bool active = false;
    Mode mode = Mode::none;
    int art_bg = 3;  // menu: BG3; title: BG0 or BG1 (alternates)
    std::uint64_t epoch = 0;
    std::uint64_t last_frame = ~0ull;
    std::uint16_t scroll_x = 0;
    std::uint16_t scroll_y = 0;
    std::uint16_t map[1024];  // copy of the art layer's 32x32 tilemap
    // Title only: copy of the OTHER art layer's map (BG0's at 0x0000
    // when art_bg is 1, BG1's at 0x0800 when art_bg is 0). The two
    // title maps are two different flame frames, not byte copies, so
    // title_hold must compare each layer against its own copy.
    std::uint16_t map_other[1024];
};
inline Latch latch;

// Title fade-out hold: the moment Start is pressed the scene/phase
// bytes switch to the file-select loader, but the title layer config
// (DISPCNT + art BG cnt) and the art map itself stay up for ~48
// frames while the picture fades. Without a hold the margins snapped
// to black for the whole fade (v0.4 clip frames 15-22). While latched
// to the title, keep the latch as long as the live layer config still
// matches the title's AND the art map in VRAM is still byte-identical
// to the latched copy — the identity proof that this is still the
// title picture, not another screen reusing the config.
inline bool title_hold(gba::GbaBus* bus,
                       const gbarecomp::ExtendedViewFrameInfo& frame,
                       int* out_bg) {
    const auto* io = frame.io;
    if (!io || frame.io_size < 0x0C) return false;
    const std::uint16_t dispcnt = read16(io, 0x00);
    int bg = -1;
    if (dispcnt == 0x1100 && read16(io, 0x08) == 0x0001) bg = 0;
    if (dispcnt == 0x1200 && read16(io, 0x0A) == 0x0109) bg = 1;
    if (bg < 0) return false;
    const std::size_t base = bg == 1 ? 0x0800 : 0x0000;
    const auto vram = bus->vram_read_view();
    if (vram.size() < base + sizeof(latch.map)) return false;
    const std::uint16_t* stored =
        bg == latch.art_bg ? latch.map : latch.map_other;
    if (std::memcmp(vram.data() + base, stored, sizeof(latch.map)) != 0) {
        return false;
    }
    *out_bg = bg;
    return true;
}


// Mirror-continue one art layer: margin tile columns repeat the
// window's edge columns back outward with the h-flip bit toggled.
inline int mirror_entry(int scroll_x, int scroll_y, int hw_x, int screen_y,
                        std::uint16_t* out_entry) {
    const int origin_x = scroll_x >> 3;  // window's left map tile
    const int map_px = scroll_x + hw_x;
    const int map_tile = map_px >= 0 ? map_px / 8 : -((-map_px + 7) / 8);
    const int win_col = map_tile - origin_x;
    if (win_col >= 0 && win_col < 30) return gba::kWsTilemapUnavailable;
    const int src = win_col < 0 ? -win_col - 1 : 59 - win_col;
    if (src < 0 || src >= 30) return gba::kWsTilemapUnavailable;
    const int map_row = ((scroll_y + screen_y) >> 3) & 31;
    *out_entry = latch.map[map_row * 32 + ((origin_x + src) & 31)] ^ 0x0400;  // toggle hflip
    return gba::kWsTilemapReplace;
}

inline int tilemap_provider(int bg_index, int hw_x, int screen_y,
                            std::uint16_t* out_entry) {
    if (!latch.active || !out_entry || screen_y < 0 || screen_y >= 160) {
        return gba::kWsTilemapUnavailable;
    }
    if (latch.mode == Mode::menu) {
        if (bg_index == 3) {
            return mirror_entry(latch.scroll_x, latch.scroll_y, hw_x,
                                screen_y, out_entry);
        }
        if (bg_index >= 0 && bg_index < 3) {
            if (hw_x >= 0 && hw_x < 240) return gba::kWsTilemapUnavailable;
            *out_entry = kMenuBlankEntry;
            return gba::kWsTilemapReplace;
        }
        return gba::kWsTilemapUnavailable;
    }
    if (latch.mode == Mode::title) {
        if (bg_index != latch.art_bg) return gba::kWsTilemapUnavailable;
        return mirror_entry(latch.scroll_x, latch.scroll_y, hw_x, screen_y,
                            out_entry);
    }
    return gba::kWsTilemapUnavailable;
}

inline void unlatch() {
    if (gba::g_ws_tilemap_provider == &tilemap_provider) {
        gba::g_ws_tilemap_provider = nullptr;
        gba::g_ws_authored_margin_layers = 0;
        gba::clear_read_only_wide_bg_providers();
    }
    latch.active = false;
    latch.mode = Mode::none;
}

inline void refresh(gba::GbaBus* bus,
                    const gbarecomp::ExtendedViewFrameInfo& frame) {
    // Art layer geometry is pinned by the signatures: menu BG3 map at
    // VRAM 0x1800; title art map at VRAM 0x0000 (BG0) or 0x0800 (BG1).
    const std::size_t base = latch.mode == Mode::menu
        ? 0x1800
        : (latch.art_bg == 1 ? 0x0800 : 0x0000);
    const auto vram = bus->vram_read_view();
    if (vram.size() < base + sizeof(latch.map)) return;
    std::memcpy(latch.map, vram.data() + base, sizeof(latch.map));
    if (latch.mode == Mode::title) {
        const std::size_t other = latch.art_bg == 1 ? 0x0000 : 0x0800;
        if (vram.size() >= other + sizeof(latch.map_other)) {
            std::memcpy(latch.map_other, vram.data() + other,
                        sizeof(latch.map_other));
        }
    }
    const unsigned reg = 0x10 + static_cast<unsigned>(latch.art_bg) * 4;
    if (!frame.io || frame.io_size < reg + 4) return;
    latch.scroll_x = read16(frame.io, reg) & 0x1FF;
    latch.scroll_y = read16(frame.io, reg + 2) & 0x1FF;
}

inline void latch_on(gba::GbaBus* bus,
                     const gbarecomp::ExtendedViewFrameInfo& frame, Mode mode,
                     int art_bg) {
    latch.active = true;
    latch.mode = mode;
    latch.art_bg = art_bg;
    latch.epoch = frame.state_epoch;
    latch.last_frame = frame.frame_count;
    refresh(bus, frame);
    gba::g_ws_tilemap_provider = &tilemap_provider;
    gba::g_ws_authored_margin_layers = 1;
    gba::publish_read_only_wide_bg_providers(nullptr, true);
}

// Per-frame policy, called from update_field_view after the battle
// branch. Returns true while the title/menu latch owns the margins.
inline bool update_ui_view(const gbarecomp::ExtendedViewFrameInfo* frame) {
    if (!frame || (!menu_enabled() && !title_enabled())) {
        if (latch.active) unlatch();
        return false;
    }
    gba::GbaBus* bus = gbarecomp::active_bus();
    if (!bus) {
        if (latch.active) unlatch();
        return false;
    }
    // A new run / restored state replaces VRAM wholesale; drop and
    // re-prove (frame_count regression marks a fresh run_game).
    if (latch.active && (frame->state_epoch != latch.epoch ||
                         frame->frame_count < latch.last_frame)) {
        unlatch();
    }
    if (frame->view_width <= 240) {  // native view: nothing to extend
        if (latch.active) unlatch();
        return false;
    }
    Mode want = Mode::none;
    int want_bg = 3;
    if (menu_enabled() && menu_signature(*frame)) {
        want = Mode::menu;
    } else if (title_enabled()) {
        const int bg = title_signature(bus, *frame);
        if (bg >= 0) {
            want = Mode::title;
            want_bg = bg;
        } else if (latch.active && latch.mode == Mode::title &&
                   title_hold(bus, *frame, &want_bg)) {
            want = Mode::title;  // fade-out hold (see title_hold)
        }
    }
    if (want == Mode::none) {
        if (latch.active) unlatch();
        return false;
    }
    if (!latch.active || latch.mode != want) {
        latch_on(bus, *frame, want, want_bg);
    } else {
        latch.art_bg = want_bg;  // title art layer may have alternated
        latch.last_frame = frame->frame_count;
        refresh(bus, *frame);
        if (gba::g_ws_tilemap_provider != &tilemap_provider) {
            gba::g_ws_tilemap_provider = &tilemap_provider;
        }
        gba::g_ws_authored_margin_layers = 1;
        gba::publish_read_only_wide_bg_providers(nullptr, true);
    }
    return true;
}

}  // namespace menu_view
}  // namespace bof1r
