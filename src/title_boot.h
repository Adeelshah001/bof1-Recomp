#pragma once

#include <cstdint>
#include <cstring>

#include "gba_bus.h"
#include "runtime_bus_bridge.h"

namespace bof1r {

inline bool title_ready() {
    auto* bus = gbarecomp::active_bus();
    if (!bus) return false;

    const auto* iwram = bus->iwram_ptr();
    std::uint32_t scene = 0;
    std::uint32_t input = 0;
    std::memcpy(&scene, iwram + 0x16F0, sizeof(scene));
    std::memcpy(&input, iwram + 0x16FC, sizeof(input));
    if (scene != 0x080013D5 || input != 0x08003301 || iwram[0x4861] != 6) return false;

    // The title's own Start handler skips its animation while phase is zero.
    // In phase one, that same input would open the file-select screen.
    static bool skipped_animation = false;
    const auto phase = iwram[0x485A];
    const auto subphase = iwram[0x485B];
    if (!skipped_animation && phase == 0 && subphase >= 3 && iwram[0x0858] == 0) {
        bus->write8(0x0300441A, 1);
        skipped_animation = true;
    }
    const auto display = bus->io().read16(0x00);
    if (phase != 1 || subphase != 2 || iwram[0x0858] != 0 ||
        (display != 0x1100 && display != 0x1200)) return false;

    // The animation also uses the title callbacks. Require the opaque logo
    // and copyright sprites in hardware OAM before revealing the window.
    const auto* oam = bus->oam_ptr();
    unsigned seen = 0;
    for (unsigned slot = 0; slot < 128; ++slot) {
        std::uint16_t attrs[3];
        std::memcpy(attrs, oam + slot * 8, sizeof(attrs));
        if ((attrs[0] & 0x0300u) == 0x0200u) continue;
        const auto y = attrs[0] & 0xffu;
        const auto x = attrs[1] & 0x1ffu;
        const auto tile = attrs[2] & 0x3ffu;
        if (x == 32 && y == 16 && tile == 0x000) seen |= 1;
        if (x == 96 && y == 16 && tile == 0x008) seen |= 2;
        if (x == 8 && y == 136 && tile == 0x200) seen |= 4;
    }
    return seen == 7;
}

} // namespace bof1r
