// Asset-free regression for the actual field tilemap provider.
// Build with this project's src + the packaged framework's src/{runtime,gba,armv4t}.
#include "field_view.h"

#include <array>
#include <cstdio>

namespace view = bof1r::field_view_v2;
namespace {

constexpr std::uint16_t stale_tile = 0x0234;
constexpr std::uint16_t fresh_tile = 0x0165;
constexpr std::uint16_t flipped = 0x0400;

struct Fixture {
    std::array<std::uint8_t, 65536> vram{};
    int written[64][64]{};
    bool known[64][64]{};
    bool cold[64][64]{};

    Fixture() {
        auto& latch = view::provider_latch;
        latch = {};
        latch.active = true;
        latch.shown = view::west | view::east;
        latch.vram = vram.data();
        latch.vram_size = vram.size();
        auto& ground = layer();
        ground.present = ground.dense = ground.tracked = ground.streamed = true;
        ground.scroll_x = 0;
        ground.abs_tx = 64;
        ground.written = written;
        ground.known = known;
        ground.cold = cold;
    }

    view::LayerLatch& layer() { return view::provider_latch.layers[0]; }

    // Scroll origin is the first ring slot, but we are already one full lap away.
    void tile(int column, std::uint16_t entry, int recorded_column, bool observed = true) {
        const unsigned slot = static_cast<unsigned>(column) & 63u;
        const auto offset = view::cell_offset(0, false, column, 0);
        vram[offset] = static_cast<std::uint8_t>(entry & 0xff);
        vram[offset + 1] = static_cast<std::uint8_t>(entry >> 8);
        written[slot][0] = recorded_column;
        known[slot][0] = observed;
    }
};

struct Sample {
    int action;
    std::uint16_t entry;
};

Sample sample(int hw_x) {
    std::uint16_t entry = 0;
    const auto action = view::tilemap_provider(0, hw_x, 0, &entry);
    return {action, entry};
}

unsigned failures = 0;
unsigned checks = 0;

void expect(bool success, const char* reason, Sample got) {
    ++checks;
    if (success) return;
    ++failures;
    std::fprintf(stderr, "FAIL: %s (action=%d, entry=0x%04x)\n",
                 reason, got.action, static_cast<unsigned>(got.entry));
}

void no_stale(const char* reason, int hw_x) {
    const auto got = sample(hw_x);
    // KeepWrapped would display the rejected raw cell for a direct read.
    // A replacement may use a valid mirror, but not the stale source.
    expect(got.action == gba::kWsTilemapUnavailable ||
               (got.action == gba::kWsTilemapReplace &&
                (got.entry & 0x03ffu) != stale_tile),
           reason, got);
}

void action(const char* reason, int hw_x, int expected) {
    const auto got = sample(hw_x);
    expect(got.action == expected, reason, got);
}

}  // namespace

int main() {
    {
        Fixture f;
        f.tile(31, stale_tile, 31);  // East ring31: requested abs95, last write abs31.
        f.tile(30, fresh_tile, 94);
        no_stale("east direct fallback must not resurrect abs31 at abs95", 248);
        no_stale("east frontier must not mirror from stale slot31", 256);
        action("fresh east tile still keeps", 240, gba::kWsTilemapKeepWrapped);
        f.layer().dense = false;
        action("sparse east stale tile must be unavailable", 248, gba::kWsTilemapUnavailable);
    }
    {
        Fixture f;
        f.tile(-2, stale_tile, -2);  // West ring62: requested abs62, last write abs-2.
        f.tile(-1, fresh_tile, 63);
        no_stale("west direct fallback must not resurrect abs-2 at abs62", -16);
        no_stale("west frontier must not mirror from stale slot62", -22);
        f.layer().dense = false;
        action("sparse west stale tile must be unavailable", -16, gba::kWsTilemapUnavailable);
    }
    {
        Fixture f;
        f.tile(31, fresh_tile, 95);
        f.tile(30, stale_tile, 30);
        no_stale("stale east band slot is not an isolated hole to keep", 240);
        f.tile(31, 0, 95);
        f.tile(30, fresh_tile, 94);
        f.tile(29, stale_tile, 29);
        no_stale("east mirror source remains checked with a genuine frontier", 256);
    }
    {
        Fixture f;
        f.tile(-2, fresh_tile, 62);
        f.tile(-1, stale_tile, -1);
        no_stale("stale west band slot is not an isolated hole to keep", -8);
        f.tile(-2, 0, 62);
        f.tile(-1, fresh_tile, 63);
        f.tile(0, stale_tile, 0);
        no_stale("west mirror source remains checked with a genuine frontier", -22);
    }
    {
        Fixture f;
        f.tile(31, stale_tile, 31);
        f.layer().streamed = false;
        action("bounded map retains legitimate same-ring wrap", 248, gba::kWsTilemapKeepWrapped);
        f.layer().streamed = true;
        f.tile(31, 0, 95);
        action("fresh zero is genuine empty data, not a hole to mirror", 248, gba::kWsTilemapKeepWrapped);
        f.tile(31, fresh_tile, 31, false);
        const auto got = sample(256);
        expect(got.action == gba::kWsTilemapReplace && got.entry == (fresh_tile ^ flipped),
               "unknown provenance retains the existing east mirror fallback", got);
        action("native center is not sampled by the provider", 239, gba::kWsTilemapUnavailable);
        view::provider_latch.active = false;
        action("inactive provider does not fill widescreen tiles", 256, gba::kWsTilemapUnavailable);
    }
    {
        Fixture f;
        f.layer().scroll_x = 1;
        f.tile(0, stale_tile, 0);
        f.tile(-1, stale_tile, -1);
        f.tile(30, stale_tile, 30);
        f.tile(31, stale_tile, 31);
        action("west straddle shares the center's first hardware tile", -1, gba::kWsTilemapKeepWrapped);
        action("east straddle shares the center's last hardware tile", 240, gba::kWsTilemapKeepWrapped);
        no_stale("west first full tile outside the native span still rejects stale data", -2);
        no_stale("east first full tile outside the native span still rejects stale data", 247);
    }
    {
        Fixture f;
        std::array<std::uint8_t, 0x60> io{};
        io[0x01] = 1;     // BG0 enabled.
        io[0x09] = 0x40;  // 512x256 tiled layer.
        gbarecomp::ExtendedViewFrameInfo frame{};
        frame.io = io.data();
        frame.io_size = io.size();
        frame.state_epoch = 1;
        f.tile(31, stale_tile, 0);
        view::track_layers(frame, f.vram.data(), f.vram.size());
        for (unsigned column = 1; column <= 64; ++column) {
            const auto scroll = (column * 8u) & 511u;
            io[0x10] = static_cast<std::uint8_t>(scroll);
            io[0x11] = static_cast<std::uint8_t>(scroll >> 8);
            if (column == 1) f.tile(32, fresh_tile, 0);  // A write outside the cold frame proves streaming.
            view::track_layers(frame, f.vram.data(), f.vram.size());
        }
        view::build_provider_latch(frame, f.vram.data(), f.vram.size(), view::east);
        const auto& tracked = f.layer();
        expect(tracked.tracked && tracked.streamed && tracked.abs_tx == 64 &&
                   tracked.known[31][0] && tracked.written[31][0] == 31,
               "actual tracker observes motion/streaming and retains the old slot provenance", sample(248));
        no_stale("actual tracker-to-latch path cannot reuse the old slot after a full lap", 248);
        ++frame.state_epoch;
        view::track_layers(frame, f.vram.data(), f.vram.size());
        view::build_provider_latch(frame, f.vram.data(), f.vram.size(), view::east);
        expect(f.layer().abs_tx == 0 && !f.layer().streamed && f.layer().known[31][0],
               "a new state epoch clears old streamed ownership before publishing the latch", sample(248));
        action("fresh epoch keeps the native tile established for its current column", 248, gba::kWsTilemapKeepWrapped);
    }
    std::printf("%u/%u real field-renderer provenance checks passed\n", checks - failures, checks);
    return failures != 0;
}
