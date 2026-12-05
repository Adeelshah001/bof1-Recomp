#pragma once

#include <cstdint>

namespace bof1r::battle_view {

// The guest raises its battle marker before the entry effect, but the wide
// ground renderer only owns the scene after its arena has been verified.
// Keep that handoff available at native width too, so toggling widescreen
// mid-battle cannot reclassify a later effect as the entrance.
struct EntryTransition {
    std::uint64_t epoch = ~std::uint64_t{};
    bool arena_seen = false;

    constexpr bool observe(std::uint64_t next_epoch, bool guest_in_battle,
                           bool arena_ready, bool wide) {
        if (next_epoch != epoch || !guest_in_battle) {
            epoch = next_epoch;
            arena_seen = false;
        }
        if (!guest_in_battle) return false;
        arena_seen |= arena_ready;
        return wide && !arena_seen;
    }
};

}  // namespace bof1r::battle_view
