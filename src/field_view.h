#pragma once
// Widescreen rules v2 — replaces the one-room Drogen-only rules.
//
// What changed vs the current field_view.h, in plain words:
// - The old rules only unlocked widescreen in ONE room in Drogen, using that
//   room's exact camera numbers and map number.
// - Codex's own test captures (QA/world-tiles-state1) show the overworld uses
//   the same screen layout (512x256 maps) but different camera numbers per
//   layer, a different map number, and an extra task running — so the old
//   rules can never unlock there.
// - v2 unlocks for any field scene (walking-around mode) on a 512-wide map,
//   and shows each side only when the camera is far enough from that map edge
//   that there are real tiles to draw. Title, menus and battles stay boxed,
//   same as now.

#include <cstddef>
#include <cstdint>

#include "gba_bus.h"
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

// Map is 512 px wide. A side may open only if the camera has at least that
// many real map pixels beyond the screen edge on that side.
constexpr unsigned margins(unsigned camera_x, unsigned extra_left, unsigned extra_right) {
    unsigned sides = 0;
    if (extra_left != 0 && camera_x >= extra_left) sides |= west;
    if (extra_right != 0 && camera_x + native_width + extra_right <= 512) sides |= east;
    return sides;
}

static_assert(margins(0, 22, 22) == east);          // at left edge: right side only
static_assert(margins(250, 22, 22) == (west | east)); // mid-map: both sides
static_assert(margins(272, 22, 22) == west);         // at right edge: left side only
static_assert(margins(100, 0, 0) == 0);              // no extra width asked: nothing

constexpr unsigned qualify(const gbarecomp::ExtendedViewFrameInfo& frame, const std::uint8_t* iwram) {
    const auto* io = frame.io;
    if (!iwram || !io || frame.io_size < 0x56 || frame.view_height != 160 ||
        frame.extra_left > 24 || frame.extra_right > 24) return 0;

    // Still the walking-around scene only: same checks the current version
    // uses for scene identity (field task running, scene index 1, Mode 0).
    if (iwram[task_slots] != 4 || read32(iwram, task_slots + 8) != 0x080013D5 ||
        iwram[0x33D8] != 1) return 0;
    if (read16(io, 0x00) != 0x1F00) return 0;

    // Main play layer (BG0) must be a 512x256 map (control value 0x4405,
    // seen in both the Drogen and overworld captures).
    if (read16(io, 0x08) != 0x4405) return 0;
    const unsigned camera_x = read16(io, 0x10) & 0x1FFu;
    unsigned sides = margins(camera_x, frame.extra_left, frame.extra_right);

    // BG1-BG3 scroll on their own registers and can sit at a different
    // camera than BG0. A side may open only if every enabled 512-wide
    // layer has the slack for it; otherwise that layer's margin would
    // sample past its loaded window and show seam garbage. Layers that
    // are not 512-wide don't veto — their margins already wrap inside
    // their own smaller ring today.
    const std::uint16_t dispcnt = read16(io, 0x00);
    for (unsigned layer = 1; layer < 4; ++layer) {
        if (!(dispcnt & (0x100u << layer))) continue;
        const std::uint16_t cnt = read16(io, 0x08 + layer * 2);
        if (((cnt >> 14) & 3u) != 1u) continue;  // size bits: 1 = 512x256
        const unsigned layer_camera_x = read16(io, 0x10 + layer * 4) & 0x1FFu;
        sides &= margins(layer_camera_x, frame.extra_left, frame.extra_right);
    }
    return sides;
}

}  // namespace field_view_v2

inline void update_field_view(const gbarecomp::ExtendedViewFrameInfo* frame) {
    const bool expanded = frame && frame->view_width > field_view_v2::native_width;
    unsigned sides = 0;
    if (expanded) {
        const auto* bus = gbarecomp::active_bus();
        sides = field_view_v2::qualify(*frame, bus ? bus->iwram_ptr() : nullptr);
    }
    gba::g_ws_pillarbox = expanded && sides == 0;
    gba::g_ws_pillarbox_left = expanded && !(sides & field_view_v2::west);
    gba::g_ws_pillarbox_right = expanded && !(sides & field_view_v2::east);
    gba::g_ws_obj_native_clip = expanded;
}

}  // namespace bof1r
