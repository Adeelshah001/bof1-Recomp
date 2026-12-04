#include "bof1r_jp_grassland_palette.h"

#include <cassert>

using namespace bof1r::jp_grassland;

void verify(const Group& group, const Copy& copy, std::uint8_t scene) {
    const auto source = copy.source;
    const auto dest = shadow + copy.start;
    const auto words = copy.bytes / 4u;
    std::array<std::uint8_t, 0x8000> iram{};
    iram[0x24AB] = scene;
    ArmCpuState cpu{};
    cpu.R[13] = 0x03007000;
    auto store = [&](unsigned i, std::uint32_t v) {
        for (unsigned b = 0; b != 4; ++b) iram[0x7000 + i + b] = v >> (8 * b);
    };
    auto check = [&](std::uint32_t address, bool want) {
        assert(matches(group, copy, cpu, address, iram.data()) == want);
    };
    cpu.R[15] = 0x000002DC;
    cpu.cpsr = 0x1F;
    store(36, words);
    store(40, 0x08028D7F);
    store(88, 0x080285AB);
    for (unsigned block = 0; block < copy.bytes; block += 32) {
        cpu.R[0] = source + block;
        cpu.R[1] = dest + block;
        for (unsigned byte = 0; byte < 32; byte += 4) check(source + block + byte, true);
    }
    const auto last = source + copy.bytes - 32;
    check(source + copy.bytes, false);
    check(last + 1, false);
    check(last - 4, false);  // a different 32-byte block or outside the part
    cpu.R[1] += 32;
    check(last, false);
    cpu.R[1] -= 32;
    for (unsigned other = 0; other < 256; ++other) {
        iram[0x24AB] = static_cast<std::uint8_t>(other);
        check(last, other < 8 && (group.scene_mask & (1u << other)));
    }
    iram[0x24AB] = scene;
    store(36, words == 8 ? 16 : 8);  // the wrong copy length
    check(last, false);
    store(36, words);
    store(40, 0x08028DA3);   // mirror copy, not initial palette load
    check(last, false);
    store(40, 0x08028D7F);
    store(88, 0x08028B01);   // a different decoder caller
    check(last, false);
    store(88, 0x080285AB);
    cpu.R[13] = 0x03007FFC;
    check(last, false);
    cpu.R[13] = 0x03007000;
    cpu.R[15] = 0x08026070;  // ordinary script reading the very same ROM
    check(last, false);

    cpu.R[15] = 0x080A0032;
    cpu.cpsr = 0x3F;
    cpu.R[0] = source;
    cpu.R[1] = dest;
    cpu.R[2] = words;
    cpu.R[14] = 0x08028D7F;
    store(44, 0x080285AB);
    for (unsigned byte = 0; byte < copy.bytes; byte += 4) check(source + byte, true);
    check(source - 4, false);
    check(source + copy.bytes, false);
    for (std::uint32_t other : {8u, 16u, 24u, words | (1u << 24)}) {
        if (other == words) continue;
        cpu.R[2] = other;
        check(source, false);
    }
    cpu.R[2] = words;
    cpu.R[1] += 32;
    check(source, false);
    cpu.R[1] = dest;
    cpu.R[14] = 0x0802614D;  // raw scripted read through the same BIOS veneer
    check(source, false);
}

void verify_cycle(const Group& group, std::uint8_t scene) {
    std::array<std::uint8_t, 0x8000> iram{};
    iram[0x24AB] = scene;
    ArmCpuState cpu{};
    cpu.cpsr = 0x3F;
    cpu.R[3] = 0x081A8C94;
    cpu.R[5] = 0x03000894;
    cpu.R[6] = 0x02020FC0;
    cpu.R[9] = 0x02020DC0;
    for (unsigned phase = 0; phase < 8; phase += 2) {
        for (unsigned entry = 0; entry < 8; entry += 2) {
            cpu.R[4] = entry;
            cpu.R[14] = entry == 6 ? 0x08035523 : 0x08035619;
            iram[0x894] = 0x60 + group.cycle + entry;
            for (unsigned byte : {0u, 1u}) {
                const auto addr = cycle_source + phase + entry + byte;
                const auto pc = byte ? 0x080355F0u : 0x080355EAu;
                cpu.R[byte ? 0 : 1] = addr;
                assert(matches_cycle(group, cpu, pc, addr, 1, iram.data()));
                assert(!matches_cycle(group, cpu, pc ^ 2u, addr, 1, iram.data()));
                assert(!matches_cycle(group, cpu, pc, addr, 2, iram.data()));
                assert(!matches_cycle(group, cpu, pc, cycle_source + 14u, 1, iram.data()));
                const auto wrong_phase = cycle_source + byte + (entry ? 0u : 12u);
                cpu.R[byte ? 0 : 1] = wrong_phase;
                assert(!matches_cycle(group, cpu, pc, wrong_phase, 1, iram.data()));
                cpu.R[byte ? 0 : 1] = addr;
                iram[0x894] += 2;
                assert(!matches_cycle(group, cpu, pc, addr, 1, iram.data()));
                iram[0x894] -= 2;
                iram[0x24AB] = 0;
                assert(!matches_cycle(group, cpu, pc, addr, 1, iram.data()));
                iram[0x24AB] = scene;
            }
        }
    }
}

void verify_bedroom() {
    std::array<std::uint8_t, 0x8000> iram{};
    constexpr unsigned sp = 0x7000;
    iram[0x24A4] = 6;
    ArmCpuState cpu{};
    cpu.R[13] = 0x03000000u + sp;
    auto store = [&](unsigned offset, std::uint32_t value) {
        for (unsigned b = 0; b < 4; ++b) iram[sp+offset+b] = value >> (8*b);
    };
    unsigned sum = 0;
    for (const auto& copy : bedroom_copies) {
        assert(sum == copy.start);
        sum += copy.bytes;
        const auto dest = 0x02020DE0u + copy.start;
        cpu.R[15] = 0x000002DCu;
        cpu.cpsr = 0x1F;
        store(36, copy.bytes / 4u);
        store(40, 0x08028D7Fu);
        store(88, 0x08028773u);
        for (unsigned b = 0; b < copy.bytes; b += 4) {
            cpu.R[0] = copy.source + (b & ~31u);
            cpu.R[1] = dest + (b & ~31u);
            assert(matches_bedroom(copy, cpu, copy.source+b, iram.data()));
            iram[0x24A4] = 5;
            assert(!matches_bedroom(copy, cpu, copy.source+b, iram.data()));
            iram[0x24A4] = 6;
        }
        cpu.R[15] = 0x080A0032u;
        cpu.cpsr = 0x3F;
        cpu.R[0] = copy.source;
        cpu.R[1] = dest;
        cpu.R[2] = copy.bytes / 4u;
        cpu.R[14] = 0x08028D7F;
        store(44, 0x08028773u);
        for (unsigned b = 0; b < copy.bytes; b += 4)
            assert(matches_bedroom(copy, cpu, copy.source+b, iram.data()));
        iram[0x24A4] = 5;
        assert(!matches_bedroom(copy, cpu, copy.source, iram.data()));
        iram[0x24A4] = 6;
        iram[0x24A5] = 1;
        assert(!matches_bedroom(copy, cpu, copy.source, iram.data()));
        iram[0x24A5] = 0;
        iram[0x24AB] = 1;
        assert(!matches_bedroom(copy, cpu, copy.source, iram.data()));
        iram[0x24AB] = 0;
        cpu.R[1] += 32;
        assert(!matches_bedroom(copy, cpu, copy.source, iram.data()));
        cpu.R[1] = dest;
        cpu.R[2] += 8;
        assert(!matches_bedroom(copy, cpu, copy.source, iram.data()));
        cpu.R[2] = copy.bytes / 4u;
        store(44, 0x080285ABu);
        assert(!matches_bedroom(copy, cpu, copy.source, iram.data()));
    }
    assert(sum == BedroomPalette{}.size());
}

int main() {
    verify_bedroom();
    static_assert(groups.size() == 6 && groups[0].scene_mask == 0x01 &&
                  groups[1].scene_mask == 0x0A && groups[2].scene_mask == 0x40 &&
                  groups[3].scene_mask == 0x04 && groups[4].scene_mask == 0x10 &&
                  groups[5].scene_mask == 0x20);
    static_assert(groups[3].cycle == 88 && groups[4].cycle == 56);
    static_assert(groups[3].cycle + 8 <= Palette{}.size() &&
                  groups[4].cycle + 8 <= Palette{}.size());
    verify_cycle(groups[3], 2);
    verify_cycle(groups[4], 4);
    for (const auto& group : groups) {
        unsigned sum = 0;
        for (const auto& copy : group.copies) {
            if (!copy.bytes) continue;
            assert(copy.start == sum && copy.bytes % 32 == 0);
            assert(copy.source >= 0x081A0160u && copy.source + copy.bytes <= 0x081A5520u);
            sum += copy.bytes;
            for (std::uint8_t scene = 0; scene < 8; ++scene)
                if (group.scene_mask & (1u << scene)) verify(group, copy, scene);
        }
        assert(sum == Palette{}.size());
    }
}
