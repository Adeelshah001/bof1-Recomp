// Regression for the pinned GBAS v5 AUD0 layout; no game data is read.
#include "gba_audio.h"
#include "snapshot.h"

#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <new>
#include <vector>

namespace {
using gba::GbaAudio;
using gbarecomp::debug::SnapshotReader;
using gbarecomp::debug::SnapshotWriter;

struct Mixer {
    alignas(GbaAudio) unsigned char backing[sizeof(GbaAudio)];
    GbaAudio* audio;
    explicit Mixer(unsigned char pattern) {
        std::memset(backing, pattern, sizeof(backing));
        audio = ::new (backing) GbaAudio;
    }
    ~Mixer() { audio->~GbaAudio(); }
};

void play(GbaAudio& audio) {
    audio.write_io8(0x84, 0x80);    // Enable the sound hardware.
    audio.write_io16(0x80, 0x1177); // Play square channel 1 on both outputs.
    audio.write_io16(0x82, 0x0306); // Enable DirectSound A with timer 0.
    audio.write_io16(0x62, 0xF080);
    audio.write_io16(0x64, 0x8600);
    audio.write_io32(0xA0, 0x78541230);
    audio.timer_overflow(0);
    audio.tick(3072);
}

std::vector<std::uint8_t> snapshot(const GbaAudio& audio) {
    SnapshotWriter writer;
    audio.serialize(writer);
    return writer.take_buffer();
}

int fail(const char* message) {
    std::fprintf(stderr, "AUD0 snapshot regression: %s\n", message);
    return 1;
}
} // namespace

int main() {
    Mixer pristine(0x55), alternate(0xAA);
    play(*pristine.audio);
    play(*alternate.audio);
    const auto expected = snapshot(*pristine.audio);
    if (expected != snapshot(*alternate.audio))
        return fail("same named channel and FIFO state serialized differently");
    if (expected.size() != 33126)
        return fail("v5 payload length changed");

    // v5 already accepted these alignment holes. Loading that legacy
    // representation must preserve all named fields and normalize only padding.
    constexpr std::array<std::size_t, 23> gaps = {
        10, 11, 17, 18, 19, 31, 46, 47, 53, 54, 55, 73, 81, 82, 83,
        191, 213, 214, 215, 251, 273, 274, 275,
    };
    auto legacy = expected;
    for (auto offset : gaps) {
        if (expected[offset] != 0)
            return fail("v5 padding was not normalized");
        legacy[offset] = 0xA5;
    }
    Mixer reloaded(0x33);
    SnapshotReader reader(legacy.data(), legacy.size());
    reloaded.audio->deserialize(reader);
    if (!reader.ok() || reader.remaining() || snapshot(*reloaded.audio) != expected)
        return fail("legacy padding prevented exact canonical round trip");

    std::array<std::int16_t, 128> actual{}, reference{};
    for (auto* audio : {pristine.audio, reloaded.audio}) {
        audio->discard_output();
        audio->timer_overflow(0);
        audio->tick(4096);
    }
    const auto count = pristine.audio->drain_samples(reference.data(), reference.size());
    if (!count || !std::any_of(reference.begin(), reference.begin() + count, [](auto s) { return s != 0; }))
        return fail("fixture did not produce non-silent continuation samples");
    if (reloaded.audio->drain_samples(actual.data(), actual.size()) != count || actual != reference ||
        snapshot(*reloaded.audio) != snapshot(*pristine.audio))
        return fail("restored audio continuation differed");
    std::puts("PASS: v5 AUD0 is deterministic, preserves its layout, and restores legacy audio exactly");
}
