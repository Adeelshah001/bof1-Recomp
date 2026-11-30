#pragma once
// Widescreen battle ground — whole game, every terrain.
//
// What the captures showed: a battle ground is a fixed base layout plus
// per-battle decorative blobs (dirt patches, rocks, water edge) at
// varying positions, so the margin strips cannot be canned art and no
// per-terrain art or layout data can work game-wide. The provider
// mirror-continues the LIVE tilemap instead: each margin column repeats
// the nearest window column with its horizontal-flip bit toggled, so
// the ground continues seamlessly for whatever layout the current
// battle rolled, on any terrain. No VRAM upload, no save/restore.
//
// Identification is equally generic — nothing terrain-specific: the
// battle screen setup (Mode 0, BG2 as the 256x256 ground layer) plus a
// visible ground window that is almost fully tiled. Every sampled
// battle (grassland bright/dark, cave) measured 100% filled; a menu,
// title or field screen never matches the setup, and a sparse layer
// never reaches the fill bar. The check retries each frame, so fade-in
// frames at battle start simply latch a few frames later.
// Kill switch: GBARECOMP_BOF1R_BATTLE_WIDE=0 disables the latch.

#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <cstring>

#include "gba_bus.h"
#include "gba_ppu.h"
#include "runtime.h"
#include "runtime_bus_bridge.h"

namespace bof1r {
namespace battle_view {

constexpr std::size_t kBg2MapOffset = 0x0800;  // screenbase 1
constexpr unsigned kAbsentFrameLimit = 30;

constexpr std::uint16_t read16(const std::uint8_t* bytes, std::size_t offset) {
    return static_cast<std::uint16_t>(bytes[offset] | (bytes[offset + 1] << 8));
}

inline bool enabled() {
    static const bool on = [] {
        const char* v = std::getenv("GBARECOMP_BOF1R_BATTLE_WIDE");
        return !v || std::strcmp(v, "0") != 0;
    }();
    return on;
}

// Battle IO signature: Mode 0 with all layers + windows on, BG2 = the
// ground layer (charbase 1, screenbase 1, 256x256). Scroll is read at
// latch time, not required to be zero - sampled battles sit at (264,0).
inline bool io_signature(const gbarecomp::ExtendedViewFrameInfo& frame) {
    const auto* io = frame.io;
    if (!io || frame.io_size < 0x1C) return false;
    return read16(io, 0x00) == 0x3F00 && read16(io, 0x0C) == 0x0146;
}

// Generic ground check: the visible BG2 window is a real battle floor,
// i.e. almost every tile cell is filled. Sampled battles measure 100%;
// the 90% bar leaves room for a terrain with a few genuinely empty
// cells while staying far above anything a menu, title or sparse
// overlay layer could reach. Tile entries are unaffected by palette
// fades, so this is stable through the battle-start transition.
inline bool ground_signature(gba::GbaBus* bus,
                             const gbarecomp::ExtendedViewFrameInfo& frame) {
    const auto vram = bus->vram_read_view();
    if (vram.size() < kBg2MapOffset + 2048) return false;
    const unsigned scroll_x = read16(frame.io, 0x18) & 0x1FF;
    const unsigned scroll_y = read16(frame.io, 0x1A) & 0x1FF;
    const unsigned tx0 = (scroll_x >> 3) & 31u;
    const unsigned ty0 = (scroll_y >> 3) & 31u;
    unsigned filled = 0;
    for (unsigned row = 0; row < 20; ++row) {
        const unsigned ty = (ty0 + row) & 31u;
        for (unsigned col = 0; col < 30; ++col) {
            const unsigned tx = (tx0 + col) & 31u;
            if (read16(vram.data(), kBg2MapOffset + (ty * 32u + tx) * 2u) &
                0x3FFu) {
                ++filled;
            }
        }
    }
    return filled >= 540;  // >= 90% of the 30x20 window
}

struct Latch {
    bool active = false;
    unsigned absent = 0;
    std::uint64_t last_frame = ~0ull;
    std::uint64_t epoch = 0;
    std::uint16_t scroll_x = 0;
    std::uint16_t scroll_y = 0;
    std::uint16_t map[1024];  // copy of the live BG2 tilemap (32x32)
};
inline Latch latch;

inline void refresh(gba::GbaBus* bus, const gbarecomp::ExtendedViewFrameInfo& frame) {
    std::memcpy(latch.map, bus->vram_read_view().data() + kBg2MapOffset,
                sizeof(latch.map));
    latch.scroll_x = read16(frame.io, 0x18) & 0x1FF;
    latch.scroll_y = read16(frame.io, 0x1A) & 0x1FF;
}

// Margin provider: only BG2 (the ground) gets strips; every other layer
// stays transparent in the margins. hw_x is view space (0-239 native,
// negative west, >= 240 east); the map pixel under it is scroll + hw_x.
// The window tile column is mirrored back into [0, 30) at the edges and
// the entry's horizontal-flip bit is toggled, so the ground texture
// continues across the seam.
inline int tilemap_provider(int bg_index, int hw_x, int screen_y,
                            std::uint16_t* out_entry) {
    if (!latch.active || bg_index != 2 || !out_entry || screen_y < 0 ||
        screen_y >= 160) {
        return gba::kWsTilemapUnavailable;
    }
    const int origin_x = latch.scroll_x >> 3;  // window's left map tile
    const int origin_y = latch.scroll_y >> 3;
    const int map_px = latch.scroll_x + hw_x;
    const int map_tile = map_px >= 0 ? map_px / 8 : -((-map_px + 7) / 8);
    const int win_col = map_tile - origin_x;
    if (win_col >= 0 && win_col < 30) return gba::kWsTilemapUnavailable;
    const int src_col = win_col < 0 ? -win_col - 1 : 59 - win_col;
    if (src_col < 0 || src_col >= 30) return gba::kWsTilemapUnavailable;
    const int map_col = (origin_x + src_col) & 31;
    const int map_row = (origin_y + screen_y / 8) & 31;
    *out_entry = latch.map[map_row * 32 + map_col] ^ 0x0400;  // toggle hflip
    return gba::kWsTilemapReplace;
}

inline void unlatch() {
    if (gba::g_ws_tilemap_provider == &tilemap_provider) {
        gba::g_ws_tilemap_provider = nullptr;
        gba::g_ws_authored_margin_layers = 0;
    }
    latch.active = false;
    latch.absent = 0;
}

inline void latch_on(gba::GbaBus* bus,
                     const gbarecomp::ExtendedViewFrameInfo& frame) {
    latch.active = true;
    latch.absent = 0;
    latch.epoch = frame.state_epoch;
    latch.last_frame = frame.frame_count;
    refresh(bus, frame);
    gba::g_ws_tilemap_provider = &tilemap_provider;
    gba::g_ws_authored_margin_layers = 1;
}

// extended_view_init: the runtime clears the provider globals at every
// run_game start, so latch bookkeeping resets here alongside install.
inline void install_battle_view(std::uint32_t, std::uint32_t) {
    if (gba::g_ws_tilemap_provider == &tilemap_provider) {
        gba::g_ws_tilemap_provider = nullptr;
        gba::g_ws_authored_margin_layers = 0;
    }
    latch.active = false;
    latch.absent = 0;
}

// Per-frame policy, called first from update_field_view. Returns true
// while the battle latch owns the margin globals for this frame.
inline bool update_battle_view(const gbarecomp::ExtendedViewFrameInfo* frame) {
    if (!enabled() || !frame) {
        if (latch.active) unlatch();
        return false;
    }
    gba::GbaBus* bus = gbarecomp::active_bus();
    if (!bus) {
        if (latch.active) unlatch();
        return false;
    }
    // A restored state replaces VRAM wholesale; drop and re-prove.
    if (latch.active && frame->state_epoch != latch.epoch) unlatch();
    if (frame->view_width <= 240) {  // native view: nothing to extend
        if (latch.active) unlatch();
        return false;
    }
    const bool io_ok = io_signature(*frame);
    if (latch.active) {
        if (io_ok) {
            latch.absent = 0;
            refresh(bus, *frame);
            if (gba::g_ws_tilemap_provider != &tilemap_provider) {
                gba::g_ws_tilemap_provider = &tilemap_provider;
            }
            gba::g_ws_authored_margin_layers = 1;
            return true;
        }
        if (frame->frame_count != latch.last_frame) {
            latch.last_frame = frame->frame_count;
            ++latch.absent;
        }
        if (latch.absent >= kAbsentFrameLimit) {
            unlatch();
            return false;
        }
        return true;  // grace period: ride out flashes and transitions
    }
    if (!io_ok) return false;
    if (!ground_signature(bus, *frame)) return false;
    latch_on(bus, *frame);
    return true;
}

}  // namespace battle_view

using battle_view::install_battle_view;

}  // namespace bof1r
