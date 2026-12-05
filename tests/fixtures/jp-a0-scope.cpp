#include "bof1r_jp_grassland_palette.h"

#include <cassert>
#include <utility>
#include <vector>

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

void verify_field(unsigned index) {
    std::array<std::uint8_t, 0x8000> iram{};
    constexpr unsigned sp = 0x7000;
    const auto map = field_groups[index].map;
    iram[0x24A4] = map;
    Fields data;
    for (std::size_t i = 0; i < data.size(); ++i) {
        auto& colors = data[i].emplace();
        for (std::size_t b = 0; b < colors.size(); ++b) colors[b] = b + 17u * i;
    }
    ArmCpuState cpu{};
    cpu.R[13] = 0x03000000u + sp;
    auto store = [&](unsigned offset, std::uint32_t value) {
        for (unsigned b = 0; b < 4; ++b) iram[sp+offset+b] = value >> (8*b);
    };
    auto check = [&](std::uint32_t address, bool expected, unsigned want_index, unsigned offset) {
        std::uint32_t out = 0xDEADBEEFu;
        assert(read_field(data, cpu, address, iram.data(), out) == expected);
        std::uint32_t word = 0;
        for (unsigned lane = 0; lane < 4; ++lane)
            word |= ((offset + 17u * want_index + lane) & 0xFFu) << (8u * lane);
        assert(out == (expected ? word : 0xDEADBEEFu));
    };
    unsigned sum = 0;
    for (const auto& copy : field_groups[index].copies) {
        if (!copy.bytes) continue;
        assert(sum == copy.start);
        sum += copy.bytes;
        const auto dest = 0x02020DE0u + copy.start;
        for (bool hle : {false, true}) {
            cpu.R[15] = hle ? 0x080A0032u : 0x000002DCu;
            cpu.cpsr = hle ? 0x3F : 0x1F;
            cpu.R[2] = copy.bytes / 4u;
            cpu.R[14] = 0x08028D7Fu;
            store(36, copy.bytes / 4u);
            store(40, 0x08028D7Fu);
            const unsigned caller = hle ? 44 : 88;
            store(caller, 0x08028773u);
            for (unsigned b = 0; b < copy.bytes; b += 4) {
                const unsigned block = hle ? 0 : b & ~31u;
                cpu.R[0] = copy.source + block;
                cpu.R[1] = dest + block;
                check(copy.source+b, true, index, copy.start+b);
            }
            if (map == 0) {
                assert(copy.source == 0x0819F160u && dest == 0x02020DE0u && copy.bytes == 192);
                constexpr auto alternate = 0x0819F200u;
                const auto overlap = alternate - copy.source;
                // The event bank's first 32 bytes share the default copy's last block.
                cpu.R[0] = hle ? copy.source : alternate;
                cpu.R[1] = hle ? dest : dest + overlap;
                for (unsigned b = 0; b < 32; b += 4)
                    check(alternate + b, true, index, overlap + b);
                cpu.R[2] = 16;
                store(36, 16);
                for (unsigned b = 0; b < 32; b += 4)
                    check(alternate + b, false, index, 0);  // Count alone must disambiguate.
                cpu.R[0] = alternate;
                cpu.R[1] = 0x02020E80u;
                for (unsigned b = 0; b < 64; b += 4)
                    check(alternate + b, false, index, 0);  // Original alternate registers.
                cpu.R[2] = 48;
                store(36, 48);
                check(copy.source - 4, false, index, 0);
            }
            cpu.R[0] = copy.source;
            cpu.R[1] = dest;
            check(copy.source + copy.bytes, false, index, 0);
            check(copy.source + 1, false, index, 0);
            for (unsigned other = 0; other < field_groups.size(); ++other) {
                if (other == index) continue;
                iram[0x24A4] = field_groups[other].map;
                const bool shared = field_groups[other].map >= 5 && map >= 5 &&
                    (copy.source == 0x0819FDC0u || copy.source == 0x0819FE00u);
                check(copy.source, shared, other, copy.start);
            }
            for (auto absent_map : {2u, 7u}) {
                iram[0x24A4] = absent_map;
                check(copy.source, false, index, 0);
            }
            iram[0x24A4] = map;
            auto original = data[index];
            data[index].reset();
            check(copy.source, false, index, 0);  // No borrowing the other map's companion.
            data[index] = original;
            iram[0x24A5] = 1;
            check(copy.source, false, index, 0);
            iram[0x24A5] = 0;
            iram[0x24AB] = 1;
            check(copy.source, false, index, 0);
            iram[0x24AB] = 0;
            cpu.R[1] += 32;
            check(copy.source, false, index, 0);
            cpu.R[1] = dest;
            cpu.R[2] += 8;
            store(36, cpu.R[2]);
            check(copy.source, false, index, 0);
            cpu.R[2] = copy.bytes / 4u;
            store(36, cpu.R[2]);
            store(caller, 0x080285ABu);
            check(copy.source, false, index, 0);  // Battle reader, including overlap envelope.
            store(caller, 0x08028773u);
            cpu.R[15] = 0x08026070;
            check(copy.source, false, index, 0);  // Unrelated raw reader at the same address.
        }
    }
    assert(sum == (map == 0 ? 192u : field_copy_bytes));
}

void verify_downstairs_cycle() {
    std::array<std::uint8_t, 0x8000> iram{};
    iram[0x24A4] = downstairs_map;
    ArmCpuState cpu{};
    cpu.cpsr = 0x3F;
    cpu.R[5] = 0x03000894u;
    cpu.R[6] = 0x02020FC0u;
    cpu.R[7] = 0x081A8C94u;
    iram[0x893] = 0x0B;
    for (unsigned phase = 0; phase < downstairs_cycle_bytes; phase += 8) {
        iram[0x892] = 0x68u + phase;
        for (unsigned entry = 0; entry < 8; entry += 2) {
            iram[0x894] = 0x76u + entry;
            cpu.R[4] = entry;
            cpu.R[14] = entry == 6 ? 0x0803552Bu : 0x08035573u;
            for (unsigned lane : {0u, 1u}) {
                const auto pc = lane ? 0x08035562u : 0x0803555Cu;
                const auto addr = downstairs_cycle + phase + entry + lane;
                cpu.R[lane] = addr;
                auto check = [&] { return matches_downstairs_cycle(cpu, pc, addr, 1, iram.data()); };
                assert(check());
                assert(!matches_downstairs_cycle(cpu, pc ^ 2u, addr, 1, iram.data()));
                assert(!matches_downstairs_cycle(cpu, pc, addr, 2, iram.data()));
                assert(!matches_downstairs_cycle(cpu, pc, downstairs_cycle + downstairs_cycle_bytes, 1, iram.data()));
                iram[0x24A4] = 6;
                assert(!check());
                iram[0x24A4] = downstairs_map;
                iram[0x24A5] = 1;
                assert(!check());
                iram[0x24A5] = 0;
                iram[0x24AB] = 1;
                assert(!check());
                iram[0x24AB] = 0;
                iram[0x892] ^= 8;
                assert(!check());
                iram[0x892] ^= 8;
                iram[0x894] ^= 2;
                assert(!check());
                iram[0x894] ^= 2;
                cpu.R[6] += 32;
                assert(!check());
                cpu.R[6] -= 32;
                cpu.R[lane] += 2;
                assert(!check());
                cpu.R[lane] -= 2;
                cpu.R[14] ^= 2;
                assert(!check());
                cpu.R[14] ^= 2;
            }
        }
    }
}

void verify_secondary() {
    static_assert(SecondaryPalette{}.size() == 0x6760);
    constexpr unsigned table = 0x21c11c, stream = 0x21c4fc, end = 0x21ca60;
    std::vector<std::uint8_t> rom(end);
    auto record = [&](unsigned idx, unsigned tag, unsigned relative) {
        rom[stream + idx] = tag;
        rom[stream + idx + 1] = relative;
        rom[stream + idx + 2] = relative >> 8;
    };
    record(33, 0x83, 0x4ee0); // 96 bytes from 0x081a4040, then 32 from 0x081a2560.
    record(36, 1, 0x3400);
    record(21, 1, 0x3400);    // Same source as the second part, different destination.
    record(0x121, 0, 0x3400); // Invalid zero-length recipe. No output permitted.
    std::array<std::uint8_t, 0x8000> ram{};
    SecondaryPalette colors;
    for (unsigned i = 0; i != colors.size(); ++i) colors[i] = 3u * i + 19u;
    auto setmap = [&](unsigned map) { ram[0x24a4] = map; ram[0x24a5] = map >> 8; };
    auto stack = [&](unsigned i, unsigned v) {
        for (unsigned b = 0; b < 4; ++b) ram[0x7000 + i + b] = v >> (8 * b);
    };
    for (unsigned map : {4u, 260u, 495u}) rom[table + map * 2] = 0x21;
    rom[table + 2 * 2] = 0x15; // Shared source, different row.
    rom[table + 3 * 2] = 0x21; rom[table + 3 * 2 + 1] = 1;
    rom[table + 86 * 2] = 0xff; rom[table + 86 * 2 + 1] = 0xff;
    ArmCpuState cpu{};
    const auto* iwram = ram.data();
    const auto* bytes = rom.data();
    std::size_t size = end;
    auto check = [&](unsigned addr, int offset = -1) {
        std::uint32_t out = 0xdeadbeefu, expected = out;
        if (offset >= 0) {
            expected = 0;
            for (unsigned i=0; i<4; ++i) expected |= std::uint32_t(colors[offset+i]) << (8*i);
        }
        assert(read_secondary(colors,cpu,addr,iwram,bytes,size,out) == (offset >= 0));
        assert(out == expected);
    };
    for (bool hle : {false,true}) for (unsigned part : {0u,1u}) {
        const unsigned src = part ? 0x081a2560 : 0x081a4040;
        const unsigned begin = part ? 96 : 0, n = part ? 32 : 96, dst = 0x02020f40 + begin;
        cpu.cpsr = hle ? 0x3f : 0x1f; cpu.R[15] = hle ? 0x080a0032 : 0x000002dc;
        cpu.R[13] = 0x03007000; cpu.R[14] = 0x08028d7f;
        const unsigned caller = hle ? 44 : 88;
        stack(caller,0x080291af); stack(40,0x08028d7f); stack(36,n/4); cpu.R[2] = n/4;
        for (unsigned map : {4u,260u,495u}) {
            setmap(map);
            for (unsigned off=0; off<n; off+=4) {
                const unsigned block = hle ? 0u : off & ~31u;
                cpu.R[0] = src + block; cpu.R[1] = dst + block;
                check(src+off,src+off-0x0819f360u);
            }
        }
        cpu.R[0] = src; cpu.R[1] = dst;
        for (unsigned other : {2u,3u,86u,496u,65535u}) { setmap(other); check(src); }
        setmap(495);
        size = end-1; check(src); size=end;
        bytes=nullptr; check(src); bytes=rom.data();
        iwram=nullptr; check(src); iwram=ram.data();
        // The original C loader does not consult a previous battle's scene byte.
        ram[0x24ab] = 5; check(src,src-0x0819f360u); ram[0x24ab]=0;
        record(36, 0x01, 0x6960); check(src); // A bad tail rejects even a matched prefix.
        record(36, 0x02, 0x3400); check(src); // 96+64 does not fit this shadow.
        record(36, 0x01, 0x3401); check(src); // Unaligned bank.
        record(36, 0x01, 0x3400);
        check(src-4); check(src+1); check(src+n);
        cpu.R[1] += 0x200; check(src); cpu.R[1] = dst; // Mirror copy.
        cpu.R[0] += 32; check(src); cpu.R[0] = src;
        stack(36,n/4+8); cpu.R[2] = n/4+8; check(src);
        stack(36,(n/4)|0x01000000u); cpu.R[2] = (n/4)|0x01000000u; check(src);
        stack(36,n/4); cpu.R[2]=n/4;
        for (unsigned other : {0x08028773u,0x080285abu}) { stack(caller,other); check(src); }
        stack(caller,0x080291af);
        stack(40,0x08028da3); cpu.R[14] = 0x08028da3; check(src);
        stack(40,0x08028d7f); cpu.R[14] = 0x08028d7f;
        cpu.R[13] = 0x03007ffc; check(src); cpu.R[13] = 0x03007002; check(src);
        cpu.R[13] = 0x03007000; cpu.R[15] = 0x08026070; check(src);
    }
}

void verify_secondary_event() {
    EventPalette colors{};
    for (unsigned i = 0; i < colors.size(); ++i) colors[i] = 53u * i + 7u;
    std::array<std::uint8_t, 0x8000> iram{};
    ArmCpuState cpu{};
    constexpr unsigned sp = 0x7000;
    auto slot = [&](unsigned offset, unsigned value) {
        for (unsigned b = 0; b < 4; ++b) iram[sp + offset + b] = value >> (8 * b);
    };
    struct Trace { unsigned map, src, dst, bytes, data; };
    constexpr Trace inputs[]{
        {0,0x081A4180,0,32,0}, {0,0x081A3380,32,32,32}, {0,0x081A31E0,64,32,64},
        {216,0x081A15A0,64,32,96}, {409,0x081A31E0,0,64,128},
        {409,0x081A4AE0,64,32,192}, {409,0x081A31C0,96,32,224}
    };
    for (const auto& e : inputs) for (bool hle : {false,true}) for (bool mirror : {false,true}) {
        const unsigned dst = (mirror ? 0x02021140u : 0x02020F40u) + e.dst;
        const unsigned ret = mirror ? 0x08029269u : 0x0802925Du;
        const unsigned frame = hle ? 0u : 44u;
        iram[0x24A4] = static_cast<std::uint8_t>(e.map); iram[0x24A5] = e.map >> 8;
        cpu.cpsr = hle ? 0x3Fu : 0x1Fu; cpu.R[15] = hle ? 0x080A0032u : 0x2DCu;
        cpu.R[13] = 0x03000000u + sp;
        auto transfer = [&](unsigned r) { cpu.R[14] = r; slot(40,r); };
        transfer(ret); cpu.R[2] = e.bytes/4; slot(36,e.bytes/4);
        slot(frame+12,0x08029011); slot(frame+28,0x080291B5);
        auto check = [&](unsigned src, bool hit, unsigned i = 0) {
            std::uint32_t result = 0x12345678;
            assert(read_secondary_event(colors,cpu,src,iram.data(),result) == hit);
            assert(result == (hit ? word(colors.data()+e.data+i) : 0x12345678u));
        };
        for (unsigned i=0; i < e.bytes; i+=4) {
            const auto block = hle ? 0u : i&~31u;
            cpu.R[0] = e.src + block; cpu.R[1] = dst + block;
            check(e.src+i,true,i);
        }
        cpu.R[0] = e.src; cpu.R[1] = dst;
        check(e.src+1,false); check(e.src+e.bytes,false);
        iram[0x24A4] ^= 1; check(e.src,false); iram[0x24A4] ^= 1;
        transfer(mirror ? 0x0802925Du : 0x08029269u); check(e.src,false); // Wrong half.
        transfer(0x08028D7F); check(e.src,false); transfer(ret); // Regular C reader.
        slot(frame+12,0x08029013); check(e.src,false); slot(frame+12,0x08029011);
        slot(frame+28,0x080291B7); check(e.src,false); slot(frame+28,0x080291B5);
        cpu.R[2] += 8; slot(36,e.bytes/4+8); check(e.src,false);
        cpu.R[2] = e.bytes/4; slot(36,e.bytes/4);
        cpu.R[13] = 0x03007FFCu; check(e.src,false);
    }
}

void verify_primary() {
    std::vector<std::uint8_t> rom(primary_stream_end);
    // The approved source is shared; it only belongs to this current B command.
    rom[primary_stream + 3] = 0x82;
    rom[primary_stream + 4] = 0x40;
    PrimaryPalette data{};
    for (unsigned i = 0; i < data.size(); ++i) data[i] = static_cast<std::uint8_t>(i + 7);
    constexpr auto src = secondary_base + 0x40, dst = 0x02020DE0u + 32u;
    for (bool hle : {false, true}) {
        ArmCpuState cpu{};
        std::array<std::uint8_t,0x8000> iw{};
        iw[0x24AB] = 7; // A stale battle scene is not field recipe ownership.
        cpu.R[13] = 0x03007000u;
        cpu.R[15] = hle ? 0x080A0032u : 0x2DCu;
        cpu.cpsr = hle ? 0x3Fu : 0x1Fu;
        auto slot = [&](unsigned off, std::uint32_t val) {
            for (unsigned i=0; i<4; ++i) iw[0x7000+off+i] = static_cast<std::uint8_t>(val >> (8*i));
        };
        auto reg = [&](unsigned n, std::uint32_t val) {
            if (hle) cpu.R[n] = val; else slot(4*(n-3), val);
        };
        auto check = [&](std::uint32_t a, bool expect) {
            std::uint32_t out = 0xDEADBEEFu;
            assert(read_primary(data,cpu,a,iw.data(),rom.data(),rom.size(),out) == expect);
            assert(out == (expect ? word(data.data()+(a-secondary_base)) : 0xDEADBEEFu));
        };
        reg(3,src); reg(4,64); reg(5,0x82); reg(6,6);
        reg(7,0x20); reg(8,0x02020DC0u); reg(9,0x08000000u+primary_stream); reg(10,32);
        cpu.R[2] = 16; cpu.R[14] = 0x08028D7Fu;
        slot(36,16); slot(40,0x08028D7Fu); slot(hle ? 44 : 88,0x08028773u);
        for (unsigned i=0; i<64; i+=4) {
            const auto advance = hle ? 0u : i & ~31u;
            cpu.R[0] = src + advance; cpu.R[1] = dst + advance; check(src+i,true);
        }
        cpu.R[0] = src; cpu.R[1] = dst;
        reg(6,3); check(src,false); reg(6,5); check(src,false);
        reg(6,primary_stream_end-primary_stream+3); check(src,false); reg(6,6);
        reg(9,0x08000000u+secondary_stream); check(src,false); reg(9,0x08000000u+primary_stream);
        reg(7,0x60); check(src,false); reg(7,0x20);
        reg(5,2); check(src,false); reg(5,0x82);
        reg(3,src+32); check(src,false); reg(3,src); reg(4,32); check(src,false); reg(4,64);
        reg(10,0xFFFFFFE0u); check(src,false); reg(10,32);
        slot(hle ? 44 : 88,0x080291AFu); check(src,false); slot(hle ? 44 : 88,0x08028773u);
        cpu.R[1] = dst+32; check(src,false); cpu.R[1] = dst;
        cpu.R[2] |= 1u<<24; slot(36,16u | 1u<<24); check(src,false);
        cpu.R[2] = 16; slot(36,16); check(src+1,false); check(src+64,false);
        std::uint32_t out = 19;
        assert(!read_primary(data,cpu,src,iw.data(),rom.data(),rom.size()-1,out) && out == 19);
        cpu.R[13] = 0x03007FFCu; check(src,false);
    }
}

void verify_dragon() {
    constexpr std::uint32_t bank = 0x081006A8u;
    DragonPalette colors{};
    for (unsigned i=0; i<colors.size(); ++i) colors[i] = static_cast<std::uint8_t>(i+1);
    std::array<std::uint8_t,0x8000> iw{};
    std::array<std::uint8_t,0x400> io{};
    auto store = [](auto& mem, unsigned off, std::uint32_t v) {
        for (unsigned i=0; i<4; ++i) mem[off+i] = static_cast<std::uint8_t>(v >> (8*i));
    };
    ArmCpuState cpu{};
    cpu.cpsr=0x3Fu; cpu.R[13]=0x03007000u;
    iw[0x24A4]=102; iw[0x487C]=0x7E; store(iw,0x7008,0x080078D1u);
    store(io,0xD4,bank); store(io,0xDC,0x80000010u);
    auto check = [&](std::uint32_t addr, bool yes) {
        std::uint16_t out=0xFFFF;
        assert(read_dragon(colors,cpu,addr,iw.data(),io.data(),out)==yes);
        const auto i=addr-bank;
        assert(out==(yes ? colors[i] + (std::uint16_t(colors[i+1])<<8u) : 0xFFFF));
    };
    for (auto [pc,dest] : {std::pair{0x0805875Au,0x02020EC0u}, {0x08058762u,0x020210C0u},
                           {0x0805876Cu,0x05000200u}}) {
        cpu.R[15]=pc; store(io,0xD8,dest);
        for (unsigned i=0; i<32; i+=2) check(bank+i,true);
        check(bank+32,false); check(bank+1,false); check(bank-2,false);
        store(iw,0x7008,0x0801D0E3u); check(bank,false); store(iw,0x7008,0x080078D1u);
        store(io,0xDC,0x8000000Fu); check(bank,false); store(io,0xDC,0x80000010u);
        store(io,0xD8,dest+32); check(bank,false); store(io,0xD8,dest);
        store(io,0xD4,bank+32); check(bank,false); store(io,0xD4,bank);
        iw[0x487C]=0; check(bank,false); iw[0x487C]=0x7E;
    }
    for (bool rgb : {false,true}) for (unsigned off=0; off<colors.size(); off+=2) {
        const auto index=off&31u;
        cpu.R[15]=rgb ? 0x0805854Eu : 0x08058616u; iw[0x3430]=rgb ? 0xA3u : 0u;
        cpu.R[5]=bank+off; cpu.R[6]=0x020210C0u+index; cpu.R[12]=0x02020EC0u+index;
        cpu.R[7]=15-index/2; store(iw,0x7000,off-index); check(bank+off,true);
        iw[0x487A]=0x12u; check(bank+off,false); iw[0x487A]=0; // Alternate map-102 event.
        iw[0x24A4]=101; check(bank+off,false); iw[0x24A4]=102;
        iw[0x3430]=rgb ? 0u : 0xA3u; check(bank+off,false); iw[0x3430]=rgb ? 0xA3u : 0;
        cpu.R[7]^=1; check(bank+off,false); cpu.R[7]^=1;
        cpu.R[6]+=2; check(bank+off,false); cpu.R[6]-=2;
        cpu.R[12]+=2; check(bank+off,false); cpu.R[12]-=2;
        store(iw,0x7000,(off-index)^32u); check(bank+off,false); store(iw,0x7000,off-index);
        cpu.R[15]^=2u; check(bank+off,false); cpu.R[15]^=2u;
    }
    check(bank+colors.size(),false);
    cpu.R[13]=0x03007FFCu; check(bank+190,false);
}

void verify_static_battle() {
    std::vector<std::uint8_t> rom(battle_cycles+206); BattlePalette colors{};
    constexpr auto src=secondary_base+battle_first+32u, dst=0x02020E20u+32u;
    // A two-command recipe at row 6, shared by an authenticated ordinary scene
    // and the script's intentional selector-102 alias.
    rom[battle_stream+6]=0x81; rom[battle_stream+7]=0x60; rom[battle_stream+8]=0x10;
    rom[battle_stream+9]=2; rom[battle_stream+10]=0x80; rom[battle_stream+11]=0x10;
    for (unsigned i=0; i<colors.size(); ++i) colors[i]=static_cast<std::uint8_t>(i+9);
    for (bool hle : {false,true}) for (unsigned scene : {11u,102u}) {
        ArmCpuState cpu{}; std::array<std::uint8_t,0x8000> iw{};
        cpu.cpsr=hle?0x3Fu:0x1Fu; cpu.R[15]=hle?0x080A0032u:0x2DCu; cpu.R[13]=0x03007000u;
        auto slot=[&](unsigned off,std::uint32_t v) {
            for(unsigned i=0;i<4;++i) iw[0x7000+off+i]=static_cast<std::uint8_t>(v>>(8*i));
        };
        auto reg=[&](unsigned n,std::uint32_t v) {if(hle) cpu.R[n]=v; else slot(4*(n-3),v);};
        auto set_scene=[&](unsigned id) {
            iw[0x24AB]=iw[0x487E]=static_cast<std::uint8_t>(id);
            if(id<103) {rom[battle_table+id*2]=6;rom[battle_cycles+id*2]=rom[battle_cycles+id*2+1]=0xFF;}
        };
        auto check=[&](std::uint32_t a,bool yes) {
            std::uint32_t out=0xDEADBEEFu;
            assert(read_battle(colors,cpu,a,iw.data(),rom.data(),rom.size(),out)==yes);
            assert(out==(yes?word(colors.data()+(a-secondary_base-battle_first)):0xDEADBEEFu));
        };
        set_scene(scene);reg(3,src);reg(4,64);reg(5,2);reg(6,12);reg(7,0x60);
        reg(8,0x02020DC0u);reg(9,0x08000000u+battle_stream);reg(10,32);
        cpu.R[2]=16;cpu.R[14]=0x08028D7Fu;slot(36,16);slot(40,0x08028D7Fu);
        slot(hle?44:88,0x080285ABu);
        for(unsigned i=0;i<64;i+=4) {
            const auto block=hle?0u:i&~31u;cpu.R[0]=src+block;cpu.R[1]=dst+block;check(src+i,true);
        }
        cpu.R[0]=src;cpu.R[1]=dst;
        for(unsigned id : {0u,2u,6u,89u,103u,255u}) {set_scene(id);check(src,false);}
        set_scene(scene);iw[0x487E]^=1;check(src,false);iw[0x487E]^=1;
        rom[battle_cycles+2*scene+1]=0;check(src,false);rom[battle_cycles+2*scene+1]=0xFF;
        rom[battle_table+2*scene]=9;check(src,false);rom[battle_table+2*scene]=6;
        rom[battle_stream+6]=1;check(src,false);rom[battle_stream+6]=0x81;
        reg(9,0x08000000u+primary_stream);check(src,false);reg(9,0x08000000u+battle_stream);
        slot(hle?44:88,0x08028773u);check(src,false);slot(hle?44:88,0x080285ABu);
        reg(7,0x20);check(src,false);reg(7,0x60);check(src,true);
        std::uint32_t out=19;
        assert(!read_battle(colors,cpu,src,iw.data(),rom.data(),rom.size()-1,out) && out==19);
        // Animated base ownership comes from the same selector, but only its
        // paired companion may serve a native animated (not sentinel) row.
        auto extended=rom; extended.resize(0x1A6A9E);
        iw[0x24AB]=iw[0x487E]=10;extended[battle_table+20]=6;
        extended[battle_cycles+20]=0xAB;extended[battle_cycles+21]=5;
        extended[0x1A6460+0x5AB]=0x11;
        AnimatedPalette paired{};paired[src-secondary_base-0x1000]=0x17;
        auto later=[&](bool yes){out=0xDEADBEEF;
            assert(read_animated_battle(paired,cpu,src,iw.data(),extended.data(),extended.size(),out)==yes);
            assert(out==(yes?0x17u:0xDEADBEEFu));};
        later(true);extended[battle_cycles+20]=extended[battle_cycles+21]=0xFF;later(false);
        extended[battle_cycles+20]=0xAB;extended[battle_cycles+21]=5;extended[0x1A6460+0x5AB]=0;later(false);
    }
}

// Synthetic second animation slot, nonzero phase and both lanes of each color.
void verify_animated_battle_cycle() {
    constexpr unsigned raw = 0x1A8C94, row = 0x5AB, desc = 0x1A6460 + row, rec = 0x24CC;
    std::vector<std::uint8_t> rom(raw + animated_cycle_bytes);
    std::array<std::uint8_t,0x8000> iw{};
    AnimatedPalette data{}; ArmCpuState cpu{};
    auto half = [](auto& a,unsigned p,unsigned v){ a[p]=std::uint8_t(v); a[p+1]=std::uint8_t(v>>8); };
    auto wr = [&](unsigned p,std::uint32_t v){half(iw,p,v);half(iw,p+2,v>>16);};
    auto shift = [](unsigned v){return (v - 0x58E3u) & 0xFFFFu;};
    iw[0x24AB]=iw[0x487E]=10; iw[0x16B4]=4; half(rom,battle_cycles+20,row);
    rom[desc]=0x11; const auto d=desc+9; rom[d]=0x11; rom[d+1]=2; rom[d+2]=3;
    half(rom,d+3,0xAA);half(rom,d+5,0x21u-0x499Du);half(rom,d+7,shift(0x300));
    half(rom,raw+0x302,shift(0x660)); iw[rec]=2;iw[rec+1]=3;half(iw,rec+4,0xAA);
    half(iw,rec+6,0x21);half(iw,rec+8,0x300);half(iw,rec+10,1);iw[rec+0x10]=1;
    iw[rec+0x18]=1;iw[rec+0x19]=0x11;wr(0x7014,0x03000000u+rec);half(iw,0x892,0x660);
    cpu.cpsr=0x3F;cpu.R[3]=animation_pool;cpu.R[5]=0x03000894;cpu.R[6]=0x02020FC0;
    cpu.R[9]=0x02020DC0;cpu.R[13]=0x03007000;
    for(unsigned entry : {4u,2u,0u}) for(unsigned lane: {0u,1u}) {
        const auto rel=0x660+entry+lane, addr=animation_pool+rel;
        const auto pc=lane?0x080355F0u:0x080355EAu;
        cpu.R[lane?0:1]=addr;cpu.R[4]=entry;cpu.R[14]=entry==4?0x08035523:0x08035619;
        half(iw,0x894,0xA6+entry);const auto value=std::uint8_t(0x40+entry+lane);
        data[animated_base_bytes+rel]=value;
        auto check=[&](bool yes,unsigned program,unsigned width=1u){
            std::uint32_t out=0xDEADBEEF;
            assert(read_animated_cycle(data,cpu,program,addr,width,iw.data(),rom.data(),rom.size(),out)==yes);
            assert(out==(yes?value:0xDEADBEEFu));
        };
        check(true,pc); check(false,lane?0x08035562:0x0803555C);check(false,pc,2);
        iw[0x487E]^=1;check(false,pc);iw[0x487E]^=1;
        iw[0x16B4]=0;check(false,pc);iw[0x16B4]=4;
        iw[rec+10]^=1;check(false,pc);iw[rec+10]^=1;
        iw[rec+0x18]=0;check(false,pc);iw[rec+0x18]=1;
        iw[rec+0x19]^=8;check(false,pc);iw[rec+0x19]^=8;
        iw[rec+0x10]=0;check(false,pc);iw[rec+0x10]=1;
        rom[desc]=0;check(false,pc);rom[desc]=0x11;
        iw[0x894]^=4;check(false,pc);iw[0x894]^=4;
        iw[0x7014]-=28;check(false,pc);iw[0x7014]+=28;
        for(unsigned held:{2u,4u,89u,103u}) {
            iw[0x24AB]=iw[0x487E]=static_cast<std::uint8_t>(held);check(false,pc);
        }
        iw[0x24AB]=iw[0x487E]=10;check(true,pc);
    }
}

void verify_enemy_startup() {
    constexpr unsigned table=0x2B2FBC, tile=0x1503B8, first=0x4120, species=3, row=7;
    std::vector<std::uint8_t> rom(table + 128 * 31);
    EnemyPalette colors{};
    auto half=[](auto& data,unsigned off,unsigned v){data[off]=std::uint8_t(v);data[off+1]=std::uint8_t(v>>8);};
    half(rom,table+31*species+22,row);half(rom,tile+8*row+2,first/32);
    for(unsigned i=0;i<32;++i)colors[i]=std::uint8_t(19+i);
    for(bool hle : {false,true}) for(unsigned index : {0u,1u,2u}) {
        ArmCpuState cpu{};std::array<std::uint8_t,0x8000> iw{};
        auto wr=[&](unsigned off,unsigned v){half(iw,0x7000+off,v);half(iw,0x7002+off,v>>16);};
        const auto rec=0x4F10u+8u*index, slot=(index==1u?10u:8u); // repeated species can share slot 8
        const auto src=secondary_base+first,dst=0x02020EC0u+16u*slot,caller=0x08072527u+8u*index;
        iw[0x4F11]=species;iw[rec]=1;iw[rec+1]=species;iw[rec+4]=slot;
        cpu.cpsr=hle?0x3Fu:0x1Fu;cpu.R[15]=hle?0x080A0032u:0x2DCu;cpu.R[13]=0x03007000u;
        cpu.R[0]=src;cpu.R[1]=dst;cpu.R[2]=8;cpu.R[6]=0x03000000u+rec;cpu.R[14]=0x0806D085u;
        wr(12,cpu.R[6]);wr(36,8u);wr(40,0x0806D085u);wr(hle?12u:56u,caller);
        auto check=[&](unsigned addr,bool yes){std::uint32_t out=0xDEADBEEF;
            assert(read_enemy(colors,cpu,addr,iw.data(),rom.data(),rom.size(),out)==yes);
            assert(out==(yes?word(colors.data()+(addr-src)):0xDEADBEEFu));};
        for(unsigned i=0;i<32;i+=4)check(src+i,true);
        check(src+1,false);check(src+32,false);
        iw[rec]=0;check(src,false);iw[rec]=1;
        iw[rec+1]=128;check(src,false);iw[rec+1]=species;
        for(unsigned wrongslot : {9u,12u,slot==8u?10u:8u}) {
            iw[rec+4]=static_cast<std::uint8_t>(wrongslot);cpu.R[1]=0x02020EC0u+16u*wrongslot;check(src,false);
        }
        iw[rec+4]=slot;cpu.R[1]=dst;
        if(index==2u){iw[0x4F11]=species+1;check(src,false);iw[0x4F11]=species;}
        for(unsigned wrong : {0x0805268Du,0x08073D43u,0x08073D4Bu,0x08073D53u,
                               0x08072527u+8u*((index+1)%3)}) {wr(hle?12u:56u,wrong);check(src,false);}
        wr(hle?12u:56u,caller);cpu.R[14]=0x0806D091u;wr(40,0x0806D091u);check(src,false);
        cpu.R[14]=0x0806D085u;wr(40,0x0806D085u);half(rom,table+31*species+22,0);check(src,false);
        half(rom,table+31*species+22,row);check(src,true);
    }
}

void verify_gobi_threshold() {
    constexpr unsigned table = 0x0814EE14u;
    constexpr std::array stock{10u, 14u, 16u, 17u}, improved{10u, 23u, 26u, 30u};
    for (unsigned row = 0; row < 4; ++row) for (unsigned pc : {0x080633E6u, 0x080634B0u, 0x08081766u}) {
        constexpr unsigned unchanged = 0xDEADBEEFu;
        const unsigned address = table + 12u * row + 9u;
        ArmCpuState cpu{};
        cpu.cpsr = 0x3Fu;
        cpu.R[0] = cpu.R[1] = address;
        cpu.R[2] = 3u - row;
        cpu.R[5] = cpu.R[6] = 12u * row;
        cpu.R[7] = row + 1u;
        cpu.R[9] = table;
        auto check = [&](unsigned at, unsigned addr, unsigned width, unsigned value, bool expected) {
            unsigned out = unchanged;
            assert(read_gobi_threshold(cpu, at, addr, width, value, out) == expected);
            assert(out == (expected ? improved[row] : unchanged));
        };
        check(pc, address, 1, stock[row], row != 0u);
        check(pc, address, 1, stock[row] + 1u, false);
        check(pc, address, 2, stock[row], false);
        check(pc, address, 4, stock[row], false);
        check(pc + 2, address, 1, stock[row], false);
        for (unsigned other : {address - 1u, address + 1u, address + 12u, address + 0x02000000u})
            check(pc, other, 1, stock[row], false);
        cpu.cpsr = 0x1Fu;
        check(pc, address, 1, stock[row], false);
        cpu.cpsr = 0x3Fu;
        auto& owner = cpu.R[pc == 0x08081766u ? 2 : pc == 0x080633E6u ? 5 : 6];
        ++owner;
        check(pc, address, 1, stock[row], false);
    }
}

int main() {
    verify_gobi_threshold();
    verify_enemy_startup();
    verify_animated_battle_cycle();
    verify_static_battle();
    verify_dragon();
    verify_primary();
    verify_secondary_event();
    verify_secondary();
    verify_downstairs_cycle();
    static_assert(field_groups.size() == 4 && downstairs_map == 5);
    static_assert([] {
        unsigned maps = 0;
        for (const auto& group : field_groups) {
            if (group.map > 6 || (maps & (1u << group.map))) return false;
            maps |= 1u << group.map;
            if (group.bytes != (group.map == 0 ? 192u :
                               group.map == downstairs_map ? FieldPalette{}.size() : field_copy_bytes))
                return false;
        }
        return maps == 0x63u;
    }());
    for (unsigned i = 0; i < field_groups.size(); ++i) verify_field(i);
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
