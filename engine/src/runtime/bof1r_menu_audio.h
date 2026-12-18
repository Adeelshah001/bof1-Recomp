// Render the two stock direct-sound menu cues from the validated local ROM.
// This is intentionally not a general song player.
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <span>
#include <vector>

inline std::vector<std::int16_t> bof1r_menu_cue(const std::uint8_t* rom, int cue, int rate) {
    constexpr std::size_t track_start[] = {0xEB3D8, 0xEB404};
    constexpr std::size_t track_size[] = {30, 77};
    constexpr std::size_t wave = 0x0C8870, wave_data = wave + 16;
    constexpr std::size_t voice = 0x0BB368;
    constexpr int waits[] = {0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,
                             28,30,32,36,40,42,44,48,52,54,56,60,64,66,68,72,76,78,80,84,88,90,92,96};
    auto u32 = [rom](std::size_t o) -> unsigned {
        return rom[o] | (unsigned(rom[o+1]) << 8) | (unsigned(rom[o+2]) << 16) |
               (unsigned(rom[o+3]) << 24);
    };
    if (!rom || cue < 0 || cue > 1 || rate < 8000 || rate > 192000) return {};
    if (rom[voice] || u32(voice + 4) != 0x08000000u + wave) return {};
    const auto wave_size = u32(wave + 12), loop = u32(wave + 8);
    if (!wave_size || wave_size > 0x4000 || loop >= wave_size ||
        u32(wave) != 0x40000000u) return {};
    const std::span<const std::uint8_t> track(rom + track_start[cue], track_size[cue]);
    struct Note { double position, step; int stop, velocity, envelope, stage; };
    std::vector<Note> notes;
    std::vector<std::int16_t> pcm;
    auto at = std::size_t{};
    int run = 0, key = 60, velocity = 127, volume = 127, end_tick = 0;
    bool fine = false;
    const int attack = rom[voice + 8], decay = rom[voice + 9],
              sustain = rom[voice + 10], release = rom[voice + 11];
    // Tempo 150 (command byte 75) advances approximately one MP2K tick
    // per GBA VBlank. Integer ADSR matches the original cue envelope stages.
    for (int tick = 0; tick < 180; ++tick) {
        while (!fine && tick >= end_tick) {
            if (at >= track.size()) return {};
            int op = track[at++];
            if (op < 0x80) {
                if (!run) return {};
                op = run;
                --at;
            } else if (op >= 0xBD) run = op;
            if (op >= 0x80 && op <= 0xB0) end_tick += waits[op - 0x80];
            else if (op == 0xB1) fine = true;
            else if (op >= 0xD0) {
                if (at < track.size() && track[at] < 0x80) key = track[at++];
                if (at < track.size() && track[at] < 0x80) velocity = track[at++];
                int gate = 0;
                if (at < track.size() && track[at] < 0x80) gate = track[at++];
                const double freq = (u32(wave + 4) / 1024.0) *
                                    std::pow(2.0, (key - rom[voice + 1]) / 12.0);
                if (notes.size() >= 16) return {};
                notes.push_back({0, freq / rate, tick + waits[op - 0xCF] + gate,
                                 velocity, 0, 0});
            } else {
                if (at >= track.size()) return {};
                const int value = track[at++];
                if (op == 0xBE) volume = value;
                else if (op == 0xBD) {
                    // Original sequence selects voice 3 right before FINE, after the final note.
                    if (value != 7 && value != 3) return {};
                } else if (op == 0xBB) {
                    if (value != 75) return {};
                } else if (op == 0xBC) {
                    if (value != 0) return {};
                } else if (op != 0xBF && op != 0xC1) return {}; // pan cancels in the mono downmix
            }
        }
        for (auto& n : notes) {
            if (fine || tick >= n.stop) n.stage = 3;
            if (n.stage == 3) n.envelope = (n.envelope * release) >> 8;
            else if (n.stage == 0) {
                n.envelope = std::min(255, n.envelope + attack);
                if (n.envelope == 255) n.stage = 1;
            } else if (n.stage == 1) {
                n.envelope = std::max(sustain, (n.envelope * decay) >> 8);
                if (n.envelope == sustain) n.stage = 2;
            }
        }
        std::erase_if(notes, [](const Note& n) { return n.stage == 3 && n.envelope == 0; });
        if (fine && notes.empty()) {
            while (!pcm.empty() && pcm.back() == 0) pcm.pop_back();
            return pcm;
        }
        const auto until = static_cast<std::size_t>(std::lround((tick + 1) * rate / 59.7275));
        while (pcm.size() < until) {
            int mix = 0;
            for (auto& n : notes) {
                auto sample = rom[wave_data + static_cast<std::size_t>(n.position)];
                const int signed_sample = sample < 128 ? sample : int(sample) - 256;
                mix += signed_sample * n.envelope * volume * n.velocity / (255 * 127);
                n.position += n.step;
                if (n.position >= wave_size)
                    n.position = loop + std::fmod(n.position - loop, wave_size - loop);
            }
            // Match the stock menu's mono cue level (measured from live A/B
            // against the same menu with no input) without overtaking game audio.
            pcm.push_back(static_cast<std::int16_t>(std::clamp(mix * 3 / 4, -32768, 32767)));
        }
    }
    return {};
}
