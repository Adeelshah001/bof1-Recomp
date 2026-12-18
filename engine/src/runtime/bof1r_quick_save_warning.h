#pragma once

#include "../gba/sha1.h"

#include <algorithm>
#include <array>
#include <cstdint>
#include <span>
#include <string_view>

namespace bof1r::quick_save {
struct WarningLine {
    std::uint32_t start;
    std::uint8_t width;
    std::array<std::uint8_t,24> replacement;
};

// Only the now-inaccurate warning uses these exact original native lines.
inline constexpr WarningLine kUsaWarning[] = {
    {0x0fbbcf, 21, {0x42, 0x56, 0x5c, 0x02, 0x4a, 0x48, 0x55, 0x02, 0x53, 0x56, 0x48, 0x4b, 0x02, 0x5b, 0x4f, 0x50, 0x5a}},
    {0x0fbbe5, 24, {0x5a, 0x48, 0x5d, 0x4c, 0x02, 0x48, 0x4e, 0x48, 0x50, 0x55, 0xef}},
    {0x0fbbfe, 21, {}},
    {0x0fbc14, 5, {}},
};
inline constexpr std::string_view kUsaHash = "ae03479c3df5ab9ba5658de5a4cf3190f3bca01c";

inline constexpr WarningLine kEuropeWarning[] = {
    {0x1831cd, 21, {0x42, 0x56, 0x5c, 0x02, 0x4a, 0x48, 0x55, 0x02, 0x53, 0x56, 0x48, 0x4b, 0x02, 0x5b, 0x4f, 0x50, 0x5a}},
    {0x1831e3, 24, {0x5a, 0x48, 0x5d, 0x4c, 0x02, 0x48, 0x4e, 0x48, 0x50, 0x55, 0xef}},
    {0x1831fc, 21, {}},
    {0x183212, 5, {}},
    {0x18348d, 24, {0x2c, 0x4c, 0x5b, 0x5b, 0x4c, 0x02, 0x5a, 0x48, 0x5c, 0x5d, 0x4c, 0x4e, 0x48, 0x59, 0x4b, 0x4c}},
    {0x1834a6, 18, {0x59, 0x4c, 0x5a, 0x5b, 0x4c, 0x02, 0x4b, 0x50, 0x5a, 0x57, 0x56, 0x55, 0x50, 0x49, 0x53, 0x4c, 0xef}},
    {0x1834b9, 21, {}},
    {0x1834cf, 21, {}},
    {0x18335f, 13, {0x2d, 0x50, 0x4c, 0x5a, 0x4c, 0x59}},
    {0x18336d, 12, {0x3c, 0x57, 0x50, 0x4c, 0x53, 0x5a, 0x5b, 0x48, 0x55, 0x4b}},
    {0x18337a, 9, {0x49, 0x53, 0x4c, 0x50, 0x49, 0x5b, 0xef}},
};
inline constexpr std::string_view kEuropeHash = "0494ba660078814c59e5818d20c827e98b38fe6e";

inline constexpr WarningLine kJapanWarning[] = {
    {0x0fcb63, 17, {0x51, 0x60, 0x4e, 0x72, 0x4f, 0x61}},
    {0x0fcb7c, 14, {0x60, 0x51, 0x6f, 0x66, 0x54}},
};
inline constexpr std::string_view kJapanHash = "cccce1975cf32b0d9552d75b548b218530f91dbf";

inline bool set_warning(std::span<std::uint8_t> rom, unsigned region) {
    if (rom.size() != 0x400000 || region > 2) return false;
    const std::span<const WarningLine> lines = region == 0 ? std::span(kUsaWarning, std::size(kUsaWarning)) :
        region == 1 ? std::span(kEuropeWarning, std::size(kEuropeWarning)) :
                      std::span(kJapanWarning, std::size(kJapanWarning));
    const auto sha = region == 0 ? kUsaHash : region == 1 ? kEuropeHash : kJapanHash;
    std::array<std::uint8_t, 256> original{};
    std::size_t length = 0;
    for (const auto& line : lines) {
        const auto n = std::size_t(line.width) + 1;
        if (line.start+n > rom.size() || length+n > original.size()) return false;
        std::copy_n(rom.begin()+line.start,n,original.begin()+length);
        length += n;
    }
    if (gba::sha1(original.data(),length).hex() != sha) return false;
    for (const auto& line : lines) {
        // Keep every original address and terminator; nothing reaches ROM on disk.
        std::copy_n(line.replacement.begin(),line.width,rom.begin()+line.start);
    }
    return true;
}
} // namespace bof1r::quick_save
