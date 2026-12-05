#pragma once
// Widescreen battle ground — whole game, every terrain.
//
// Two margin sources, in order:
// 1. AUTHORED (primary): the battle is identified at entry by
//    (MAP_ID, script byte) — IWRAM scene record +0xA4 / +0xAB —
//    through the pair table in battle_looks_data.h (trace #8's
//    enumeration over the fixed assembly, trace #10). The margins
//    are the approved wide scene's extended-tilemap entries for
//    that look (trace #10 wide set). Only entries are shipped: the
//    PPU renders them with the LIVE battle's tiles and palette, so
//    the margins match the live palette in every day/night blend
//    state (trace #9) — the dark twins share the bright tilemap
//    and need no separate data. Before engaging, the live centre
//    window is hashed and must equal the look's centre hash; any
//    mismatch keeps the mirror fallback below. Scripted battles
//    carry no pair; identify() falls back to a byte-only scan of
//    the scripted table (battle_looks_data.h), proven by the same
//    centre hash, before giving up to the mirror.
// 2. MIRROR (fallback): mirror-continue the LIVE tilemap — each
//    margin column repeats the nearest window column with its
//    horizontal-flip bit toggled. Used for unmapped battles
//    (hash mismatches, unidentified scenes) so margins are never
//    black.
//
// Battle detection is generic — nothing terrain-specific: the
// battle screen setup (Mode 0, BG2 as the 256x256 ground layer)
// plus a visible ground window that is almost fully tiled. Every
// sampled battle (grassland bright/dark, cave) measured 100%
// filled; a menu, title or field screen never matches the setup,
// and a sparse layer never reaches the fill bar. The check retries
// each frame, so fade-in frames at battle start latch a few frames
// later.
// Kill switches: GBARECOMP_BOF1R_BATTLE_WIDE=0 disables the latch;
// GBARECOMP_BOF1R_BATTLE_AUTHORED=0 forces mirror-only (A/B tests);
// GBARECOMP_BOF1R_BATTLE_SCRIPTED=0 disables the scripted-battle
// byte scan in identify() (AUTHORED=0 disables it too).

#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <cstring>

#include "battle_entry.h"
#include "battle_looks_data.h"
#include "gba_bus.h"
#include "gba_ppu.h"
#include "runtime.h"
#include "runtime_bus_bridge.h"

namespace bof1r {
namespace battle_view {

constexpr std::size_t kBg2MapOffset = 0x0800;  // screenbase 1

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

inline bool authored_enabled() {
    static const bool on = [] {
        const char* v = std::getenv("GBARECOMP_BOF1R_BATTLE_AUTHORED");
        return !v || std::strcmp(v, "0") != 0;
    }();
    return on;
}

inline bool scripted_enabled() {
    static const bool on = [] {
        const char* v = std::getenv("GBARECOMP_BOF1R_BATTLE_SCRIPTED");
        return !v || std::strcmp(v, "0") != 0;
    }();
    return on;
}

// Battle IO signature: Mode 0 with BG2 on, BG2 = the ground layer
// (charbase 1, screenbase 1, 256x256). Scroll is read at latch time,
// not required to be zero - sampled battles sit at (264,0). Layer and
// window enables and BG2's priority bits are NOT pinned: the victory
// screen changes them while still standing on the arena, and the old
// exact DISPCNT == 0x3F00 && BG2CNT == 0x0146 match made it snap to
// pillarboxes before the battle had actually exited.
inline bool io_signature(const gbarecomp::ExtendedViewFrameInfo& frame) {
    const auto* io = frame.io;
    if (!io || frame.io_size < 0x1C) return false;
    const std::uint16_t dispcnt = read16(io, 0x00);
    const std::uint16_t bg2cnt = read16(io, 0x0C);
    return (dispcnt & 0x07u) == 0 && !(dispcnt & 0x80u) &&
           (dispcnt & 0x0400u) &&
           ((bg2cnt >> 2) & 3u) == 1 && ((bg2cnt >> 8) & 0x1Fu) == 1 &&
           ((bg2cnt >> 14) & 3u) == 0;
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

// (MAP_ID, script byte) -> look (0-based), or -1 when unmapped.
// MAP_ID is the scene record's u16 at IWRAM 0x03002484 (+0xA4); the
// script byte the battle was started with sits at +0xAB (verified
// in-battle by the trace #10 override captures).
inline int find_look(std::uint16_t mid, std::uint8_t byte) {
    if (mid >= 496) return -1;
    const unsigned lo = battle_looks::kMapPairBegin[mid];
    const unsigned hi = battle_looks::kMapPairBegin[mid + 1];
    for (unsigned i = lo; i < hi; ++i) {
        if (battle_looks::kPairByte[i] == byte) {
            return battle_looks::kPairLook[i];
        }
    }
    return -1;
}

// Script byte -> scripted look (0-based), or -1. Scripted battles
// are absent from the pair table (their pairs were never reachable
// as random fights), but their script bytes are pairwise distinct,
// so the byte alone selects the look; identify() still requires
// the centre-hash proof before engaging.
inline int find_scripted_look(std::uint8_t byte) {
    for (int i = 0; i < battle_looks::kScriptedCount; ++i) {
        if (battle_looks::kScriptedByte[i] == byte) {
            return battle_looks::kScriptedLook[i];
        }
    }
    return -1;
}

// FNV-1a-64 over the latched map's centre window entries, in window
// order — the same hash the generator computed over the look's
// ground tilemap (rows 0..19 x cols 1..30 at the battle scroll
// origin). A match proves the live ground IS the look's ground, so
// its margin entries continue the real scene.
inline std::uint64_t centre_hash(const std::uint16_t* map,
                                 unsigned scroll_x, unsigned scroll_y) {
    std::uint64_t h = 14695981039346656037ull;
    const unsigned ox = (scroll_x >> 3) & 31u;
    const unsigned oy = (scroll_y >> 3) & 31u;
    for (unsigned r = 0; r < 20; ++r) {
        for (unsigned c = 0; c < 30; ++c) {
            const std::uint16_t e = map[((oy + r) & 31u) * 32u + ((ox + c) & 31u)];
            h = (h ^ (e & 0xFFu)) * 1099511628211ull;
            h = (h ^ (e >> 8)) * 1099511628211ull;
        }
    }
    return h;
}

struct Latch {
    bool active = false;
    std::uint64_t epoch = 0;
    std::uint64_t latch_frame = 0;
    std::uint16_t scroll_x = 0;
    std::uint16_t scroll_y = 0;
    std::uint16_t map[1024];  // copy of the live BG2 tilemap (32x32)
    int look = -1;            // identified battle look, -1 = mirror
};
inline Latch latch;
inline EntryTransition entry;

// Identify the latched battle. Runs at latch-on and retries for a
// few frames after (the scene record and ground settle during the
// entry fade). Any failure leaves look = -1 (mirror fallback).
inline void identify(gba::GbaBus* bus) {
    if (!authored_enabled() || latch.look >= 0) return;
    const std::uint8_t* iw = bus->iwram_ptr();
    if (!iw) return;
    const std::uint8_t byte = iw[0x248B];
    const std::uint64_t live_hash =
        centre_hash(latch.map, latch.scroll_x, latch.scroll_y);
    const int look = find_look(read16(iw, 0x2484), byte);
    if (look >= 0 && live_hash == battle_looks::kCentreHash[look]) {
        latch.look = look;
        return;
    }
    // Pair miss or pair hash mismatch: the pair look is disproven
    // (or absent), so try the scripted table before giving up to
    // the mirror. A pair hit that proves out returned above and
    // can never be stolen by this scan.
    if (!scripted_enabled()) return;
    const int scripted = find_scripted_look(byte);
    if (scripted < 0 || scripted == look) return;
    if (live_hash != battle_looks::kCentreHash[scripted]) return;
    latch.look = scripted;
}

inline void refresh(gba::GbaBus* bus, const gbarecomp::ExtendedViewFrameInfo& frame) {
    const auto vram = bus->vram_read_view();
    if (vram.size() < kBg2MapOffset + sizeof(latch.map)) return;
    std::memcpy(latch.map, vram.data() + kBg2MapOffset, sizeof(latch.map));
    latch.scroll_x = read16(frame.io, 0x18) & 0x1FF;
    latch.scroll_y = read16(frame.io, 0x1A) & 0x1FF;
}

// Margin provider: only BG2 (the ground) gets strips; every other layer
// stays transparent in the margins. hw_x is view space (0-239 native,
// negative west, >= 240 east); the map pixel under it is scroll + hw_x.
// With an identified look, margin cells come from the look's wide
// scene (battle_looks_data.h): window cols -4..-1 and 30..33 map to
// slots 0..3 and 4..7, rows are map rows. Otherwise the window tile
// column is mirrored back into [0, 30) at the edges and the entry's
// horizontal-flip bit is toggled, so the ground texture continues
// across the seam (fallback).
inline int tilemap_provider(int bg_index, int hw_x, int screen_y,
                            std::uint16_t* out_entry) {
    if (!latch.active || bg_index != 2 || !out_entry || screen_y < 0 ||
        screen_y >= 160) {
        return gba::kWsTilemapUnavailable;
    }
    const int origin_x = latch.scroll_x >> 3;  // window's left map tile
    const int map_px = latch.scroll_x + hw_x;
    const int map_tile = map_px >= 0 ? map_px / 8 : -((-map_px + 7) / 8);
    const int win_col = map_tile - origin_x;
    if (win_col >= 0 && win_col < 30) return gba::kWsTilemapUnavailable;
    // Row from the full pixel sum: (scroll_y >> 3) + screen_y / 8 is a
    // row off whenever scroll_y has a sub-tile part (screen shakes).
    const int map_row = ((latch.scroll_y + screen_y) >> 3) & 31;
    if (latch.look >= 0) {
        int slot = -1;
        if (win_col >= -4 && win_col < 0) slot = win_col + 4;
        if (win_col >= 30 && win_col <= 33) slot = win_col - 26;
        if (slot >= 0) {
            // Rows past the wide scene's rendered window are zero
            // padding in the generated table (rows 28..31 for every
            // look, 20..27 for most): a vertical shake that wraps
            // scroll_y up there must not paint tile 0. Fall through
            // to the mirror below, which reads the live tilemap and
            // has real data for every row. No data row in the
            // shipped table is all-zero, so this never overrides
            // real authored data.
            const auto& row = battle_looks::kMargins[latch.look][map_row];
            bool row_empty = true;
            for (int s = 0; s < 8; ++s) row_empty = row_empty && row[s] == 0;
            if (!row_empty) {
                *out_entry = row[slot];
                return gba::kWsTilemapReplace;
            }
        }
    }
    const int src_col = win_col < 0 ? -win_col - 1 : 59 - win_col;
    if (src_col < 0 || src_col >= 30) return gba::kWsTilemapUnavailable;
    const int map_col = (origin_x + src_col) & 31;
    *out_entry = latch.map[map_row * 32 + map_col] ^ 0x0400;  // toggle hflip
    return gba::kWsTilemapReplace;
}

inline void unlatch() {
    if (gba::g_ws_tilemap_provider == &tilemap_provider) {
        gba::g_ws_tilemap_provider = nullptr;
        gba::g_ws_authored_margin_layers = 0;
        gba::clear_read_only_wide_bg_providers();
    }
    latch.active = false;
    latch.look = -1;
}

inline void latch_on(gba::GbaBus* bus,
                     const gbarecomp::ExtendedViewFrameInfo& frame) {
    latch.active = true;
    latch.epoch = frame.state_epoch;
    latch.latch_frame = frame.frame_count;
    latch.look = -1;
    refresh(bus, frame);
    identify(bus);
    gba::g_ws_tilemap_provider = &tilemap_provider;
    gba::g_ws_authored_margin_layers = 1;
    gba::publish_read_only_wide_bg_providers(nullptr, true);
}

// extended_view_init: the runtime clears the provider globals at every
// run_game start, so latch bookkeeping resets here alongside install.
inline void install_battle_view(std::uint32_t, std::uint32_t) {
    if (gba::g_ws_tilemap_provider == &tilemap_provider) {
        gba::g_ws_tilemap_provider = nullptr;
        gba::g_ws_authored_margin_layers = 0;
        gba::clear_read_only_wide_bg_providers();
    }
    latch.active = false;
    latch.look = -1;
    entry = {};
    gba::g_ws_battle_entry_backdrop = 0;
}

// Per-frame policy, called first from update_field_view. Returns true
// while the battle latch owns the margin globals for this frame.
inline bool update_battle_view(const gbarecomp::ExtendedViewFrameInfo* frame) {
    gba::g_ws_battle_entry_backdrop = 0;
    if (!enabled() || !frame) {
        entry = {};
        if (latch.active) unlatch();
        return false;
    }
    gba::GbaBus* bus = gbarecomp::active_bus();
    if (!bus) {
        entry = {};
        if (latch.active) unlatch();
        return false;
    }
    // A restored state replaces VRAM wholesale; drop and re-prove.
    if (latch.active && frame->state_epoch != latch.epoch) unlatch();
    const bool wide = frame->view_width > 240;
    const bool io_ok = io_signature(*frame);
    const auto* iwram = bus->iwram_ptr();
    // Exact USA guest byte, raised by the common battle entry before both
    // the random encounter and scripted fades; cleared when battle ends.
    const bool guest_in_battle = iwram && iwram[0x485F] == 1;
    const bool entry_pending = !entry.arena_seen || entry.epoch != frame->state_epoch;
    const bool arena_ready = io_ok && (latch.active ||
        ((wide || (guest_in_battle && entry_pending)) && ground_signature(bus, *frame)));
    gba::g_ws_battle_entry_backdrop =
        entry.observe(frame->state_epoch, guest_in_battle, arena_ready, wide);
    if (!wide) {  // native view: only observe the handoff
        if (latch.active) unlatch();
        return false;
    }
    if (latch.active) {
        if (io_ok) {
            refresh(bus, *frame);
            if (latch.look < 0 &&
                frame->frame_count - latch.latch_frame <= 90) {
                identify(bus);  // ground/record may settle after latch
            }
            if (gba::g_ws_tilemap_provider != &tilemap_provider) {
                gba::g_ws_tilemap_provider = &tilemap_provider;
            }
            gba::g_ws_authored_margin_layers = 1;
            gba::publish_read_only_wide_bg_providers(nullptr, true);
            return true;
        }
        // The IO signature is gone: the scene really changed (battle
        // -> field). Drop the margins now instead of holding stale
        // ones for a 30-frame grace period. The relaxed io_signature
        // keeps the victory screen latched, so this fires only on
        // real transitions.
        unlatch();
        return false;
    }
    if (!arena_ready) return false;
    latch_on(bus, *frame);
    return true;
}

}  // namespace battle_view

using battle_view::install_battle_view;

}  // namespace bof1r
