#pragma once

#include <cstddef>
#include <cstdint>
#include <cstring>
#include <initializer_list>
#include <utility>

namespace gbarecomp::bof1r_xp {

constexpr std::size_t kDisplayTable = 0x1E3ED4;
constexpr std::size_t kBattleTable = 0x2D39EC;
constexpr int kLevels = 98;
constexpr int kCharacters = 8;
constexpr std::size_t kTableSize = 3 * kLevels * kCharacters;
constexpr const char* kOriginalSha1 = "9344dcd2c815e6a5f54ead51dc45d734c3141506";

inline std::uint32_t read(const std::uint8_t* table, int actor, int level) {
    const auto* p = table + 3 * (actor * kLevels + level - 2);
    return p[0] | (std::uint32_t(p[1]) << 8) | (std::uint32_t(p[2]) << 16);
}

inline void write(std::uint8_t* table, int actor, int level, std::uint32_t xp) {
    auto* p = table + 3 * (actor * kLevels + level - 2);
    for (int i = 0; i < 3; ++i) p[i] = static_cast<std::uint8_t>(xp >> (i * 8));
}

// Only called for the exact, verified Improved USA image. Stock rows in
// these four prefixes missed the same level/10 divisor used immediately
// after them. Leave later working balance intact.
inline void correct(std::uint8_t* rom) {
    auto* battle = rom + kBattleTable;
    for (const auto& [actor, last] : {std::pair{3,21}, {4,22}, {5,19}, {6,49}}) {
        for (int level = 11; level <= last; ++level)
            write(battle, actor, level, read(battle, actor, level) * 10 / level);
    }
    // Restore the observed divisor for isolated bad rows. The duplicate
    // level 24 entry on actor 4 sits between two valid neighbors instead.
    write(battle, 0, 89, 2820000 / 8);
    write(battle, 6, 89, 3031000 / 8);
    write(battle, 6, 98, 3517000 / 8);
    write(battle, 7, 58, 1298000 * 10 / 58);
    write(battle, 4, 24, (read(battle, 4, 23) + read(battle, 4, 25)) / 2);
    // The battle threshold is authoritative; the HUD and level setter
    // must agree. Stat-growth tables have different consumers and stay distinct.
    std::memcpy(rom + kDisplayTable, battle, kTableSize);
}

}  // namespace gbarecomp::bof1r_xp
