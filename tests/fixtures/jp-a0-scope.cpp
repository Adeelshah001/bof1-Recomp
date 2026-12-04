#include "bof1r_jp_grassland_palette.h"

#include <cassert>

using namespace bof1r::jp_grassland;

void verify(const Group& group, std::uint8_t scene) {
    const auto source = group.source;
    std::array<std::uint8_t, 0x8000> iram{};
    iram[0x24AB] = scene;
    ArmCpuState cpu{};
    cpu.R[13] = 0x03007000;
    auto store = [&](unsigned i, std::uint32_t v) {
        for (unsigned b = 0; b != 4; ++b) iram[0x7000 + i + b] = v >> (8 * b);
    };
    auto check = [&](std::uint32_t address, bool want) {
        assert(matches(group, cpu, address, iram.data()) == want);
    };
    cpu.R[15] = 0x000002DC;
    cpu.cpsr = 0x1F;
    store(36, 24);
    store(40, 0x08028D7F);
    store(88, 0x080285AB);
    for (unsigned block : {0u, 32u, 64u}) {
        cpu.R[0] = source + block;
        cpu.R[1] = shadow + block;
        for (unsigned byte = 0; byte < 32; byte += 4) check(source + block + byte, true);
    }
    check(source + 96, false);
    check(source + 65, false);
    check(source + 60, false);  // a different 32-byte block of the same palette
    cpu.R[1] += 32;
    check(source + 64, false);
    cpu.R[1] -= 32;
    for (unsigned other = 0; other < 256; ++other) {
        iram[0x24AB] = static_cast<std::uint8_t>(other);
        check(source + 64, other < 8 && (group.scene_mask & (1u << other)));
    }
    iram[0x24AB] = scene;
    store(36, 8);            // the raw one-bank event loader
    check(source + 64, false);
    store(36, 24);
    store(40, 0x08028DA3);   // mirror copy, not initial palette load
    check(source + 64, false);
    store(40, 0x08028D7F);
    store(88, 0x08028B01);   // a different decoder caller
    check(source + 64, false);
    store(88, 0x080285AB);
    cpu.R[13] = 0x03007FFC;
    check(source + 64, false);
    cpu.R[13] = 0x03007000;
    cpu.R[15] = 0x08026070;  // ordinary script reading the very same ROM
    check(source + 64, false);

    cpu.R[15] = 0x080A0032;
    cpu.cpsr = 0x3F;
    cpu.R[0] = source;
    cpu.R[1] = shadow;
    cpu.R[2] = 24;
    cpu.R[14] = 0x08028D7F;
    store(44, 0x080285AB);
    for (unsigned byte = 0; byte < 96; byte += 4) check(source + byte, true);
    check(source - 4, false);
    check(source + 96, false);
    cpu.R[2] = 8;  // first chunk of a neighboring multi-copy scene
    check(source, false);
    cpu.R[2] = 16;
    check(source, false);
    cpu.R[2] = 24;
    cpu.R[14] = 0x0802614D;  // raw scripted read through the same BIOS veneer
    check(source, false);
}

int main() {
    static_assert(groups.size() == 3 && groups[0].scene_mask == 0x01 &&
                  groups[1].scene_mask == 0x0A && groups[2].scene_mask == 0x40);
    for (std::size_t i = 0; i < groups.size(); ++i) {
        for (unsigned byte = 0; byte < Palette{}.size(); ++byte)
            assert(group_index(groups[i].source + byte) == i);
        for (std::uint8_t scene = 0; scene < 8; ++scene)
            if (groups[i].scene_mask & (1u << scene)) verify(groups[i], scene);
    }
    assert(group_index(groups[0].source - 4) == groups.size());
    assert(group_index(groups[1].source + Palette{}.size()) == groups.size());
    assert(group_index(groups.back().source + Palette{}.size()) == groups.size());
}
