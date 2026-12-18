#pragma once
#include <cstdint>
#include <span>

// USA field layer decoder. Reads only the current player's verified ROM and
// live memory used by the game's native field builder. No artwork, translated
// guest function, or mutable guest pointer is embedded here.
namespace bof1r::field_map_edges {
using Bytes = std::span<const std::uint8_t>;
struct Memory {
    Bytes rom, ewram, iwram;
};
struct Margin {
    bool active = false;
    std::uint16_t tile[21][8]{};
    bool valid[21][8]{};
    unsigned row0 = 0;
    static int slot(int col) {
        return col >= -3 && col <= 0 ? col + 3 : col >= 30 && col <= 33 ? col - 26 : -1;
    }
    bool lookup(int col, int ring_row, std::uint16_t &entry) const {
        const int i = slot(col);
        const unsigned y = (static_cast<unsigned>(ring_row) - row0) & 31u;
        if (!active || i < 0 || y >= 21 || !valid[y][i])
            return false;
        entry = tile[y][i];
        return true;
    }
};
inline unsigned u16(Bytes a, unsigned off) { return a[off] | (unsigned(a[off + 1]) << 8); }
inline std::uint32_t u32(Bytes a, unsigned off) {
    return u16(a, off) | (std::uint32_t(u16(a, off + 2)) << 16);
}
struct Decoder {
    Memory m;
    unsigned pa, pb, pc, end, na, nb, flags, bias;
    bool overlay;
    int start_x, start_y;
    bool init(Memory mem, int bg, unsigned sx, unsigned sy) {
        m = mem;
        if (m.ewram.size() != 0x40000 || m.iwram.size() != 0x8000 || m.rom.size() < 0xb0 ||
            m.rom.size() > 0x2000000 || bg < 0 || bg > 3)
            return false;
        if (u32(m.rom, 0xac) != 0x45464241u || // verified USA ABFE, little endian
            m.iwram[0x33d8] != 1 || u16(m.iwram, 0x2508) != 0 || u16(m.iwram, 0x40ec) != 0)
            return false;
        overlay = bg < 2;
        const unsigned r = 0x23e0 + 0x50 * unsigned(bg & 1);
        if (u16(m.iwram, r + 0x38) != ((bg & 1) ? 0x1000u : 0u))
            return false;
        unsigned base[4];
        for (unsigned i = 0; i < 4; ++i) {
            const auto a = u32(m.iwram, r + 0x1c + 4 * i);
            if (a < 0x08000000u || a - 0x08000000u >= m.rom.size())
                return false;
            base[i] = a - 0x08000000u;
        }
        pa = base[0];
        pb = base[1];
        pc = base[2];
        end = base[3];
        na = u16(m.iwram, r + 0x2c);
        nb = u16(m.iwram, r + 0x2e);
        if (!na || !nb || pc >= end || pc & 1u || na > m.rom.size() - pa || nb > m.rom.size() - pb)
            return false;
        flags = u16(m.iwram, 0x2480);
        bias = u16(m.iwram, 0x418c);
        // Modes 0, 1 and 2 were verified against the original live field
        // converter. Other scene modes do not earn fallback ownership.
        if (flags > 2 || bias > 15)
            return false;
        const auto nearest_scroll = [](unsigned camera, unsigned reg, unsigned period) {
            return int(camera) + int((reg - camera + period / 2) & (period - 1)) - int(period / 2);
        };
        start_x = nearest_scroll(u16(m.iwram, r + 2), sx, 512) - int(sx & 7);
        start_y = nearest_scroll(u16(m.iwram, r + 6), sy, 256) - int(sy & 7);
        return true;
    }
    bool get(int col, int row, std::uint16_t &out) const {
        const unsigned x = std::uint16_t(start_x + col * 8), y = std::uint16_t(start_y + row * 8);
        const unsigned zone = ((x & 0x1f00) >> 8) + ((y & 0xff00) >> 3);
        const unsigned idx =
            (unsigned(m.ewram[0x2b1c0 + zone]) << 6) + ((x & 0xe0) >> 5) + ((y & 0xe0) >> 2);
        if (idx >= na)
            return false;
        const unsigned attrs =
            m.ewram[0xd280 + idx] | m.ewram[0x131b0 + idx] | m.ewram[0x810 + idx];
        const unsigned header = (attrs << 8) | (unsigned(m.rom[pa + idx]) << 2);
        const unsigned quad = header + ((x & 16) >> 4) + ((y & 16) >> 3);
        if (quad >= nb)
            return false;
        const unsigned meta =
            ((unsigned(m.ewram[0x171b0 + quad]) << 8) | m.rom[pb + quad]) & 0x1fff;
        // This scene mode can call the live animated/special tile
        // handler. Do not claim geometry whose live override was not decoded.
        if (flags == 2 && meta == 1)
            return false;
        const unsigned within = meta * 8 + ((x & 8) >> 2) + ((y & 8) >> 1);
        if (within + 2 > end - pc)
            return false;
        const unsigned raw = u16(m.rom, pc + within);
        // The field converter's priority overlay is the same entry only
        // where the source requests it, and tile zero everywhere else.
        if (overlay && !(raw & 0x2000)) {
            out = 0;
            return true;
        }
        out = std::uint16_t((raw & 0x3ff) | (((((raw >> 10) & 7) + bias) & 15) << 12) |
                            ((raw >> 4) & 0xc00));
        return true;
    }
};
// Accept a layer for this frame only if every native tile, including
// fractional-scroll boundary tiles, matches the live hardware map exactly.
// An unrecognized scene, animated override or changed tile uses the existing
// path; an unsupported offscreen cell also falls back individually.
template <class Read>
inline void prepare(Margin &out, Memory mem, int bg, unsigned sx, unsigned sy, Read read) {
    out.active = false;
    Decoder d{};
    if (!d.init(mem, bg, sx, sy))
        return;
    const unsigned cols = (sx & 7) ? 31 : 30, rows = (sy & 7) ? 21 : 20;
    for (unsigned y = 0; y < rows; ++y)
        for (unsigned x = 0; x < cols; ++x) {
            std::uint16_t e;
            if (!d.get(int(x), int(y), e) || e != read(int(x), int(y)))
                return;
        }
    out.row0 = sy >> 3;
    for (unsigned y = 0; y < 21; ++y)
        for (int i = 0; i < 8; ++i) {
            const int x = i < 4 ? i - 3 : i + 26;
            out.valid[y][i] = y < rows && d.get(x, int(y), out.tile[y][i]);
        }
    out.active = true;
}
} // namespace bof1r::field_map_edges
