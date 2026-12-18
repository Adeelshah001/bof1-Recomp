#pragma once
#include <algorithm>
#include <cstdint>

namespace gbarecomp {

enum class Bof1rDisplayFilter : int { Off, Scanlines, Bilinear };
constexpr int kBof1rMaxDisplayFilter = static_cast<int>(Bof1rDisplayFilter::Bilinear);
struct Bof1rScanlineBand { int y = 0, height = 0; };

// Darken only a part of each output row-band, never a full source pixel row.
// A 1x or smaller/fractional target without 2 output rows per source row is
// left unchanged. Use the actual presented height, not the selected scale.
constexpr Bof1rScanlineBand bof1r_scanline_band(int row, int native_height, int output_height) {
    if (native_height <= 0 || output_height < 1 || output_height / native_height < 2 ||
        row < 0 || row >= native_height) return {};
    const int start = static_cast<int>(std::int64_t{row} * output_height / native_height);
    const int end = static_cast<int>(std::int64_t{row + 1} * output_height / native_height);
    const int height = std::max(1, (end - start) / 3);
    return {end - height, height};
}

} // namespace gbarecomp
