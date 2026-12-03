#pragma once
// Widescreen rules v5 — replaces the one-room Drogen-only rules.
//
// In plain words: widescreen unlocks in any walking-around scene, and each
// side opens only when the game has actually loaded tiles into the margin
// strip on that side. That is judged per layer at the layer's own scroll,
// because the ground is not always on BG0 (on the overworld it is BG2/BG3,
// scrolling in a different phase — following BG0 was why a side could
// stay black even though the ground was loaded there). A half-loaded
// strip keeps its side closed rather than showing a ragged edge, and a
// side changes only after the decision holds for a few frames, so edges
// don't flicker while walking. Battles own their margins via
// battle_view and the title/menu family via menu_view (both called
// below, before these field rules).

#include <cstddef>
#include <cstdint>

#include "battle_view.h"
#include "gba_bus.h"
#include "menu_view.h"
#include "gba_ppu.h"
#include "runtime.h"
#include "runtime_bus_bridge.h"

namespace bof1r {
namespace field_view_v2 {

constexpr unsigned native_width = 240;
constexpr unsigned west = 1;
constexpr unsigned east = 2;
constexpr std::size_t task_slots = 0x16E8;

constexpr std::uint16_t read16(const std::uint8_t* bytes, std::size_t offset) {
    return static_cast<std::uint16_t>(bytes[offset] | (bytes[offset + 1] << 8));
}

constexpr std::uint32_t read32(const std::uint8_t* bytes, std::size_t offset) {
    return read16(bytes, offset) |
        (static_cast<std::uint32_t>(read16(bytes, offset + 2)) << 16);
}

// How much of one horizontal band of a layer is filled with loaded tiles,
// in percent. The band starts at texel x = first (may be negative) and is
// width pixels wide, sampled at the layer's own scroll over the visible
// rows. Texel positions wrap inside the layer's 512px tilemap ring,
// exactly as the renderer samples them. Entries past the area the game
// has loaded are tile 0.
inline unsigned band_filled_percent(const std::uint8_t* vram,
                                    unsigned screenbase, int first,
                                    unsigned scroll_y, unsigned width,
                                    bool tall = false) {
    // width 0 would underflow the column count below into a
    // billions-wide scan. qualify() never passes it today; keep it
    // that way by construction.
    if (width == 0) return 0;
    unsigned filled = 0, total = 0;
    // A sub-tile scroll shows parts of 21 tile rows, not 20. Columns are
    // sampled one tile per 8px step — the strip decision is per tile,
    // not per pixel. A 512x512 layer (tall) wraps over 64 tile rows in
    // two stacked 32-row screen blocks (+0x1000), not 32.
    const unsigned rows = (scroll_y & 7u) != 0 ? 21u : 20u;
    const unsigned row_mask = tall ? 63u : 31u;
    const unsigned ty0 = (scroll_y >> 3) & row_mask;
    // Step over every tile column the strip touches. With a sub-tile
    // scroll the strip spans one partial column more than width/8, and
    // the old 8px-step loop never sampled that outermost column — the
    // far-right grass strip over ocean at scroll_x & 7 != 0 was a
    // wrapped column the sampler simply never looked at.
    const unsigned base = static_cast<unsigned>(first) & 511u;
    const unsigned columns = ((width - 1u + (base & 7u)) >> 3) + 1u;
    for (unsigned row = 0; row < rows; ++row) {
        const unsigned ty = (ty0 + row) & row_mask;
        for (unsigned col = 0; col < columns; ++col) {
            const unsigned tex = (base + (col << 3)) & 511u;
            const unsigned tx = tex >> 3;
            // VRAM is 64 KB: a 512x512 layer based near the top of
            // VRAM would otherwise compute an offset past the end.
            const std::size_t off = (screenbase + (tx >= 32 ? 0x800u : 0u) +
                (tall && ty >= 32 ? 0x1000u : 0u) +
                (((ty & 31u) * 32u + (tx & 31u)) * 2u)) & 0xFFFFu;
            ++total;
            if (read16(vram, off) & 0x3FFu) ++filled;
        }
    }
    return total ? filled * 100u / total : 0;
}

// NOTE (build 3.7 verification): a "frontier veto" — closing a side
// whose outermost strip column is still empty — was tried twice and
// measured worse than the glitch: the game streams only ~16px past the
// viewport, so the outer column is empty during essentially EVERY
// scroll (and often at rest), and closing on it blacked the margin for
// 191/200 frames of an eastward overworld walk (baseline flash: 5).
// The ~6px stale sliver at the Drogen coast is the price of showing
// the strip at all; it cannot be removed from here without a
// per-column mask in the renderer, which this header does not own.

// qualify() result when the frame is not a field scene at all (menu,
// transition, battle, forced blank): the caller boxes immediately.
// Distinct from 0, which means "field scene, but neither side is
// loaded" and goes through the normal drop debounce like any other
// side loss.
constexpr unsigned not_field = ~0u;

inline unsigned qualify(const gbarecomp::ExtendedViewFrameInfo& frame,
                        const std::uint8_t* iwram, const std::uint8_t* vram) {
    const auto* io = frame.io;
    if (!iwram || !vram || !io || frame.io_size < 0x56 || frame.view_height != 160 ||
        frame.extra_left > 24 || frame.extra_right > 24) return not_field;

    // Still the walking-around scene only: same checks the current version
    // uses for scene identity (field task running, scene index 1, Mode 0).
    if (iwram[task_slots] != 4 || read32(iwram, task_slots + 8) != 0x080013D5 ||
        iwram[0x33D8] != 1) return not_field;
    if ((read16(io, 0x00) & 0x07) != 0) return not_field;  // BG mode 0 only
    if (read16(io, 0x00) & 0x80u) return not_field;  // DISPCNT forced blank: nothing real to judge

    // No fixed layer anchor: which layer carries the ground varies by
    // scene (Drogen/overworld: BG0 control 0x4405 with the ground on
    // BG2/BG3 scrolling in a different ring phase; the shrine clearing:
    // BG0 is a text layer and the ground is BG2/BG3 again). Following any
    // one layer's scroll was the "right side never loads" bug — the sides
    // below are judged per layer, at each layer's own scroll.

    // Side rule (v5): judge each side by what is actually loaded in the
    // margin strip, per layer, at that layer's own scroll — the same
    // texels the renderer will sample. A side opens when at least one
    // enabled 512-wide layer's strip is mostly loaded (>= 60%) and no
    // layer's strip is torn. "Torn" is judged against the layer's own
    // density inside the visible window: a strip counts as torn only
    // when it is part-filled (10-60%) AND clearly emptier than the same
    // layer in the window (by 20+ points) — that is a genuinely
    // half-loaded ground. A sparse overlay layer (roofs, signs) is
    // sparse everywhere, window and margin alike; v4 called its margin
    // "torn" and vetoed sides whose ground was fully loaded, which is
    // why towns and interiors stayed boxed while the overworld opened.
    // A layer whose strip is empty (<= 10%) is transparent there and
    // does not vote. Layers that are not 512-wide are skipped: their
    // margins wrap inside their own smaller ring, as before.
    const std::uint16_t dispcnt = read16(io, 0x00);
    unsigned sides = 0;
    for (unsigned s = 0; s < 2; ++s) {
        const bool east_side = s == 1;
        const unsigned extra = east_side ? frame.extra_right : frame.extra_left;
        if (extra == 0) continue;
        bool any_full = false, any_torn = false;
        for (unsigned layer = 0; layer < 4; ++layer) {
            if (!(dispcnt & (0x100u << layer))) continue;
            const std::uint16_t cnt = read16(io, 0x08 + layer * 2);
            const unsigned size = (cnt >> 14) & 3u;
            if (size != 1u && size != 3u) continue;  // 512x256 or 512x512
            const unsigned screenbase = ((cnt >> 8) & 0x1Fu) * 0x800u;
            const unsigned scroll_x = read16(io, 0x10 + layer * 4) & 0x1FFu;
            const unsigned scroll_y = read16(io, 0x12 + layer * 4) & 0x1FFu;
            const int first = east_side
                ? static_cast<int>(scroll_x + native_width)
                : static_cast<int>(scroll_x) - static_cast<int>(extra);
            const unsigned pct = band_filled_percent(
                vram, screenbase, first, scroll_y, extra, size == 3u);
            if (pct >= 60) { any_full = true; continue; }
            if (pct <= 10) continue;
            const unsigned win = band_filled_percent(
                vram, screenbase, static_cast<int>(scroll_x), scroll_y,
                native_width, size == 3u);
            if (pct + 20 < win) any_torn = true;
        }
        if (any_full && !any_torn) sides |= east_side ? east : west;
    }
    return sides;
}

}  // namespace field_view_v2

inline void update_field_view(const gbarecomp::ExtendedViewFrameInfo* frame) {
    // Hysteresis state: a side may only change after the new decision has
    // held for a few frames in a row. Without it, a decision that flaps
    // (scroll hovering at a threshold, content appearing column by column
    // while walking) shows as flicker on that edge.
    static unsigned published_sides = 0;
    static unsigned pending_sides = 0;
    static unsigned pending_frames = 0;
    static unsigned dropping_sides = 0;
    static unsigned drop_frames = 0;

    // A restored state / soft reset starts a new epoch: yesterday's
    // side decisions must not carry into the new scene.
    static std::uint64_t last_epoch = ~0ull;
    if (frame && frame->state_epoch != last_epoch) {
        last_epoch = frame->state_epoch;
        published_sides = pending_sides = 0;
        pending_frames = 0;
        dropping_sides = 0;
        drop_frames = 0;
    }

    // While a battle is latched wide, the battle branch owns the
    // margin globals (provider strips instead of pillarbox). The field
    // rules below run unchanged whenever it is not latched.
    if (battle_view::update_battle_view(frame)) {
        published_sides = pending_sides = 0;
        pending_frames = 0;
        dropping_sides = 0;
        drop_frames = 0;
        gba::g_ws_pillarbox = false;
        gba::g_ws_pillarbox_left = false;
        gba::g_ws_pillarbox_right = false;
        gba::g_ws_obj_native_clip =
            frame && frame->view_width > field_view_v2::native_width;
        return;
    }
    // Title / menu family: menu_view owns the margins while its latch
    // holds (mirrored art continuation instead of pillarboxes).
    if (menu_view::update_ui_view(frame)) {
        published_sides = pending_sides = 0;
        pending_frames = 0;
        gba::g_ws_pillarbox = false;
        gba::g_ws_pillarbox_left = false;
        gba::g_ws_pillarbox_right = false;
        gba::g_ws_obj_native_clip =
            frame && frame->view_width > field_view_v2::native_width;
        return;
    }
    const bool expanded = frame && frame->view_width > field_view_v2::native_width;
    unsigned sides = 0;
    bool in_field = false;
    if (expanded) {
        const auto* bus = gbarecomp::active_bus();
        sides = field_view_v2::qualify(
            *frame, bus ? bus->iwram_ptr() : nullptr,
            bus ? bus->vram_read_view().data() : nullptr);
        in_field = sides != field_view_v2::not_field;
        if (!in_field) sides = 0;
    }
    if (!expanded || !in_field) {
        // Leaving the field (menu, transition, battle, forced blank):
        // box immediately. A field frame where neither side qualifies
        // (sides == 0 from qualify) is NOT this: it is a side loss like
        // any other and takes the debounced drop below — mid-scroll the
        // two sides' streaming dips can overlap for a frame, and boxing
        // at once plus the 5-frame reopen hold was the overworld
        // black-margin flash.
        published_sides = pending_sides = 0;
        pending_frames = 0;
        dropping_sides = 0;
        drop_frames = 0;
    } else if (published_sides & ~sides) {
        // A side that stops qualifying used to drop at once, but a
        // brief mid-scroll dip (the strip sampler catching a column
        // mid-stream while walking) then needed the full 5-frame
        // reopen hold, so the margin flashed black for the whole
        // walk. Debounce the drop: measured dips run 3 frames at the
        // rig's 2px/frame scroll and the column reload window is
        // ~5-6 frames at play speed, so the drop holds for 6 frames —
        // a dip that recovers never shows, and a real stop still
        // drops quickly. (Leaving the field, forced blank and epoch
        // changes still box immediately, above.)
        const unsigned dropped = published_sides & ~sides;
        if (dropped != dropping_sides) {
            dropping_sides = dropped;
            drop_frames = 1;
        } else if (++drop_frames >= 6) {
            published_sides &= sides;
            pending_sides = sides;
            pending_frames = 0;
            dropping_sides = 0;
            drop_frames = 0;
        }
    } else if (sides == published_sides) {
        pending_sides = sides;
        pending_frames = 0;
        dropping_sides = 0;
        drop_frames = 0;
    } else if (sides == pending_sides) {
        // A recovering decision must not leave a half-spent drop
        // debounce behind: the next dip would inherit it and drop
        // early. (This branch and the else below previously kept
        // dropping_sides/drop_frames untouched.)
        dropping_sides = 0;
        drop_frames = 0;
        if (++pending_frames >= 5) {
            published_sides = sides;
            pending_frames = 0;
        }
    } else {
        pending_sides = sides;
        pending_frames = 1;
        dropping_sides = 0;
        drop_frames = 0;
    }
    const unsigned shown = published_sides;
    gba::g_ws_pillarbox = expanded && shown == 0;
    gba::g_ws_pillarbox_left = expanded && !(shown & field_view_v2::west);
    gba::g_ws_pillarbox_right = expanded && !(shown & field_view_v2::east);
    gba::g_ws_obj_native_clip = expanded;
}

}  // namespace bof1r
