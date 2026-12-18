#pragma once
// Widescreen rules v5 — replaces the one-room Drogen-only rules.
//
// In plain words: widescreen unlocks in any walking-around scene, and each
// side opens only when the game has actually loaded tiles into the margin
// strip on that side. That is judged per layer at the layer's own scroll,
// because the ground is not always on BG0 (on the overworld it is BG2/BG3,
// scrolling in a different phase — following BG0 was why a side could
// stay black even though the ground was loaded there). A half-loaded
// strip keeps its side closed rather than showing a ragged edge, and a
// side changes only after the decision holds for a few frames, so edges
// don't flicker while walking. Battles own their margins via
// battle_view and the title/menu family via menu_view (both called
// below, before these field rules).

#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <cstring>

#include "battle_view.h"
#include "field_map_edges.h"
#include "gba_bus.h"
#include "menu_view.h"
#include "gba_ppu.h"
#include "runtime.h"
#include "runtime_bus_bridge.h"

namespace bof1r {
namespace field_view_v2 {

constexpr unsigned native_width = 240;
constexpr unsigned west = 1;
constexpr unsigned east = 2;
constexpr std::size_t task_slots = 0x16E8;

constexpr std::uint16_t read16(const std::uint8_t* bytes, std::size_t offset) {
    return static_cast<std::uint16_t>(bytes[offset] | (bytes[offset + 1] << 8));
}

constexpr std::uint32_t read32(const std::uint8_t* bytes, std::size_t offset) {
    return read16(bytes, offset) |
        (static_cast<std::uint32_t>(read16(bytes, offset + 2)) << 16);
}

// How much of one horizontal band of a layer is filled with loaded tiles,
// in percent. The band starts at texel x = first (may be negative) and is
// width pixels wide, sampled at the layer's own scroll over the visible
// rows. Texel positions wrap inside the layer's 512px tilemap ring,
// exactly as the renderer samples them. Entries past the area the game
// has loaded are tile 0.
inline unsigned band_filled_percent(const std::uint8_t* vram,
                                    unsigned screenbase, int first,
                                    unsigned scroll_y, unsigned width,
                                    bool tall = false) {
    // width 0 would underflow the column count below into a
    // billions-wide scan. qualify() never passes it today; keep it
    // that way by construction.
    if (width == 0) return 0;
    unsigned filled = 0, total = 0;
    // A sub-tile scroll shows parts of 21 tile rows, not 20. Columns are
    // sampled one tile per 8px step — the strip decision is per tile,
    // not per pixel. A 512x512 layer (tall) wraps over 64 tile rows in
    // two stacked 32-row screen blocks (+0x1000), not 32.
    const unsigned rows = (scroll_y & 7u) != 0 ? 21u : 20u;
    const unsigned row_mask = tall ? 63u : 31u;
    const unsigned ty0 = (scroll_y >> 3) & row_mask;
    // Step over every tile column the strip touches. With a sub-tile
    // scroll the strip spans one partial column more than width/8, and
    // the old 8px-step loop never sampled that outermost column — the
    // far-right grass strip over ocean at scroll_x & 7 != 0 was a
    // wrapped column the sampler simply never looked at.
    const unsigned base = static_cast<unsigned>(first) & 511u;
    const unsigned columns = ((width - 1u + (base & 7u)) >> 3) + 1u;
    for (unsigned row = 0; row < rows; ++row) {
        const unsigned ty = (ty0 + row) & row_mask;
        for (unsigned col = 0; col < columns; ++col) {
            const unsigned tex = (base + (col << 3)) & 511u;
            const unsigned tx = tex >> 3;
            // VRAM is 64 KB: a 512x512 layer based near the top of
            // VRAM would otherwise compute an offset past the end.
            const std::size_t off = (screenbase + (tx >= 32 ? 0x800u : 0u) +
                (tall && ty >= 32 ? 0x1000u : 0u) +
                (((ty & 31u) * 32u + (tx & 31u)) * 2u)) & 0xFFFFu;
            ++total;
            if (read16(vram, off) & 0x3FFu) ++filled;
        }
    }
    return total ? filled * 100u / total : 0;
}

// NOTE (build 3.7 verification): a "frontier veto" — closing a side
// whose outermost strip column is still empty — was tried twice and
// measured worse than the glitch: the game streams only ~16px past the
// viewport, so the outer column is empty during essentially EVERY
// scroll (and often at rest), and closing on it blacked the margin for
// 191/200 frames of an eastward overworld walk (baseline flash: 5).
// The veto stays rejected. Task 3.8 fixes the sliver per column
// instead, through the framework's tilemap provider seam (the
// frontier provider below): qualify() judges a side only on the
// streamed texels, and the provider repairs the unstreamed columns
// the renderer would otherwise sample from the wrong side of the
// tilemap ring.

// Task 3.8 kill switch: GBARECOMP_BOF1R_FIELD_FRONTIER=0 restores the
// exact pre-3.8 field behaviour (unclamped qualify, no provider).
inline bool frontier_enabled() {
    static const bool on = [] {
        const char* v = std::getenv("GBARECOMP_BOF1R_FIELD_FRONTIER");
        return !v || std::strcmp(v, "0") != 0;
    }();
    return on;
}

// qualify() result when the frame is not a field scene at all (menu,
// transition, battle, forced blank): the caller boxes immediately.
// Distinct from 0, which means "field scene, but neither side is
// loaded" and goes through the normal drop debounce like any other
// side loss.
constexpr unsigned not_field = ~0u;

inline unsigned qualify(const gbarecomp::ExtendedViewFrameInfo& frame,
                        const std::uint8_t* iwram, const std::uint8_t* vram) {
    const auto* io = frame.io;
    if (!iwram || !vram || !io || frame.io_size < 0x56 || frame.view_height != 160 ||
        frame.extra_left > 24 || frame.extra_right > 24) return not_field;

    // Still the walking-around scene only: same checks the current version
    // uses for scene identity (field task running, scene index 1, Mode 0).
    if (iwram[task_slots] != 4 || read32(iwram, task_slots + 8) != 0x080013D5 ||
        iwram[0x33D8] != 1) return not_field;
    if ((read16(io, 0x00) & 0x07) != 0) return not_field;  // BG mode 0 only
    if (read16(io, 0x00) & 0x80u) return not_field;  // DISPCNT forced blank: nothing real to judge

    // No fixed layer anchor: which layer carries the ground varies by
    // scene (Drogen/overworld: BG0 control 0x4405 with the ground on
    // BG2/BG3 scrolling in a different ring phase; the shrine clearing:
    // BG0 is a text layer and the ground is BG2/BG3 again). Following any
    // one layer's scroll was the "right side never loads" bug — the sides
    // below are judged per layer, at each layer's own scroll.

    // Side rule (v5, amended BUG-DEEP-01): judge each side by what is
    // actually loaded in the margin strip, per layer, at that layer's
    // own scroll — the same texels the renderer will sample. A side
    // opens when at least one enabled 512-wide layer's strip is mostly
    // loaded (>= 60%). There used to be a "torn" veto: a part-filled
    // (10-60%) strip clearly emptier than its layer in the window
    // closed the side even when another layer was fully loaded. That
    // veto was the Drogen North / Camlan interior right black bar: at
    // a map edge one ground layer is patchy (wall + void) while another
    // is fully loaded, so the side stayed boxed although the margin
    // itself is covered — and the 3.8 frontier provider already paints
    // a patchy dense layer's unstreamed columns by mirror-continuation,
    // so opening shows real ground, not a ragged edge. The veto is
    // gone: a single half-loaded ground layer still cannot open a side
    // on its own (it never reaches 60%), and a strip that is empty
    // (<= 10%) is transparent there and does not vote. Layers that are
    // not 512-wide are skipped: their margins wrap inside their own
    // smaller ring, as before.
    const std::uint16_t dispcnt = read16(io, 0x00);
    unsigned sides = 0;
    for (unsigned s = 0; s < 2; ++s) {
        const bool east_side = s == 1;
        const unsigned extra = east_side ? frame.extra_right : frame.extra_left;
        if (extra == 0) continue;
        // Task 3.8 (a): judge the side on the texels the game has
        // actually streamed — it loads ~16px past the viewport, so the
        // outer ~6px of a 22px strip holds stale ring content or zeros
        // and must not vote. At Camlan the unstreamed east texels
        // dragged the strip under 60% and vetoed a margin whose
        // streamed part was fully loaded (the asymmetric 22px bar).
        const unsigned sample =
            frontier_enabled() ? (extra < 16u ? extra : 16u) : extra;
        bool any_full = false;
        for (unsigned layer = 0; layer < 4; ++layer) {
            if (!(dispcnt & (0x100u << layer))) continue;
            const std::uint16_t cnt = read16(io, 0x08 + layer * 2);
            const unsigned size = (cnt >> 14) & 3u;
            if (size != 1u && size != 3u) continue;  // 512x256 or 512x512
            const unsigned screenbase = ((cnt >> 8) & 0x1Fu) * 0x800u;
            const unsigned scroll_x = read16(io, 0x10 + layer * 4) & 0x1FFu;
            const unsigned scroll_y = read16(io, 0x12 + layer * 4) & 0x1FFu;
            const int first = east_side
                ? static_cast<int>(scroll_x + native_width)
                : static_cast<int>(scroll_x) - static_cast<int>(sample);
            const unsigned pct = band_filled_percent(
                vram, screenbase, first, scroll_y, sample, size == 3u);
            if (pct >= 60) { any_full = true; continue; }
            // A part-filled or empty strip neither opens the side nor
            // vetoes it: the margin is covered by the fully loaded
            // layer, if any, and the provider mirror-continues the
            // rest (see the side rule above).
        }
        if (any_full) sides |= east_side ? east : west;
    }
    return sides;
}

// ---- Task 3.8 (b): the frontier provider ------------------------------
// qualify() opens or closes a whole side; it cannot repair individual
// columns. The defects live in individual columns: the wide view
// exposes 22px per side but the game streams only ~16px past the
// viewport, so the outermost ~6px of each margin (east window column
// 32, west column -3) samples tilemap-ring cells the game has not
// loaded for this position — stale tiles wrapped from the far side of
// the ring (the grass sliver over the ocean east of Drogen) or zeros
// (the black bars at Camlan, on the mainland, in Drogen interiors).
// This provider is the per-column fix, through the same framework
// seam battle_view uses (g_ws_tilemap_provider +
// publish_read_only_wide_bg_providers; zero framework edits):
//   - Streamed band (east cols 30-31, west cols -2..-1): the live
//     entry is genuine — KeepWrapped, exactly the pre-3.8 rendering —
//     unless the cell is a frontier hole (below).
//   - Frontier (east col >= 32, west col <= -3): never trust the
//     ring. A dense ground layer mirror-continues its own last
//     streamed column of that row (hflip toggled, like the battle
//     mirror fallback); a sparse overlay draws nothing there.
//   - Frontier hole: a band cell that is empty while every band cell
//     between it and the frontier is empty too is the streaming
//     frontier itself — a column the game has not loaded YET — not a
//     deliberate transparent cell, so it mirror-continues as well.
//     An isolated empty band cell (real content beyond it) is a
//     genuine transparent cell and stays wrapped.
// The mirror reflects per row around that row's last streamed
// column, so a row whose frontier sits one column earlier still
// continues seamlessly. Layers that are not 512-wide keep the vanilla
// wrap (their margins wrap inside their own smaller ring, as before),
// and a layer the game's own WINOUT disables in the margins stays
// disabled — with authored margins the provider is the only window
// gate out there, so it replicates that one gate itself.
// Kill switch: GBARECOMP_BOF1R_FIELD_FRONTIER=0 (frontier_enabled()).
//
// EDGE-V044-01/02 amendment (v0.4.4 QA): the "never trust the ring"
// rule above is wrong for cells the game HAS loaded for the position
// they now show. Bounded maps (interiors, Camlon Castle) are loaded
// wholesale on entry, so their frontier cells hold genuine art — the
// mirror erased a real staircase and stone wall and duplicated
// boulders — and a genuine empty cell past a room's wall (tile 0 in
// the loaded map) was misread as a frontier hole, painting a phantom
// wall and a third bed outside the room. The provider therefore
// tracks, per layer and cell, the absolute map column the cell was
// last seen being WRITTEN for (VRAM diffed frame over frame in
// track_layers below): a cell written for the very column it now
// maps to is genuine and always KeepWrapped, zero or not. Only cells
// never written for their current column — the streaming frontier
// and stale ring slots — take the mirror/clip rules above, which
// remain exactly as measured in 3.8 for the overworld coast.

struct LayerLatch {
    field_map_edges::Margin authored;
    bool present = false;  // enabled and 512-wide in this frame
    bool dense = false;    // window density >= 60%: a ground layer
    bool tall = false;     // 512x512
    unsigned screenbase = 0;
    unsigned scroll_x = 0;
    unsigned scroll_y = 0;
    // EDGE-V044 write tracking (see track_layers): the absolute map
    // column of win_col 0, and per-cell records of the absolute
    // column each ring cell was last written for. Pointers into the
    // tracker statics; meaningful only while tracked is true.
    bool tracked = false;
    int abs_tx = 0;
    // Review P2: whether this layer has streamed since its last
    // domain reset (see LayerTrack). When true the provider compares
    // absolute columns exactly; when false it compares modulo 64
    // (legitimate wrap on a wholesale-loaded 512-wide map).
    bool streamed = false;
    // Lifecycle-hold amendment: whether the cold frame that seeded
    // this domain proved the ring is one whole wrapped map, and
    // which cells are cold-inferred marks (see LayerTrack). A cold
    // mark vouches for its recorded column exactly — and for its
    // ring repeats only when cold_whole is true.
    bool cold_whole = false;
    const int (*written)[64] = nullptr;
    const bool (*known)[64] = nullptr;
    const bool (*cold)[64] = nullptr;
};

struct ProviderLatch {
    bool active = false;
    unsigned shown = 0;  // published sides the provider may paint
    bool windows_active = false;
    std::uint16_t winout = 0;
    const std::uint8_t* vram = nullptr;
    std::size_t vram_size = 0;
    LayerLatch layers[4];
};
inline ProviderLatch provider_latch;

// Tile entry at ring tile (tx, ty) of a 512-wide layer — the same
// addressing band_filled_percent uses.
inline std::uint16_t entry_at(const LayerLatch& layer, const std::uint8_t* vram,
                              std::size_t vram_size, int tx, int ty) {
    const unsigned mtx = static_cast<unsigned>(tx) & 63u;
    const unsigned mty = static_cast<unsigned>(ty) & (layer.tall ? 63u : 31u);
    const std::size_t off = (layer.screenbase + (mtx >= 32 ? 0x800u : 0u) +
        (layer.tall && mty >= 32 ? 0x1000u : 0u) +
        (((mty & 31u) * 32u + (mtx & 31u)) * 2u)) & 0xFFFFu;
    if (off + 2 > vram_size) return 0;
    return read16(vram, off);
}

// ---- EDGE-V044: write tracking ---------------------------------------
// A ring cell is genuine iff the game wrote it for the map column it
// maps to NOW. The game reveals this itself: it writes the tilemap
// when it loads a map (wholesale, on room entry) and when it streams
// columns during scroll. track_layers diffs each present layer's
// tilemap against the previous frame's VRAM; a changed cell was
// written this frame for the column it currently maps to, so it is
// genuine for that column until the ring wraps a full cycle and the
// slot is rewritten for another column (also observed). Absolute
// columns are tracked in a per-layer accumulated frame (abs_tx = the
// absolute column of win_col 0) so a slot reused 64 columns later is
// not mistaken for its previous tenant. A scroll jump (> 8 tiles in
// one frame), a screenbase/size change, or a layer vanishing resets
// that layer's records; the same frame's diff then re-marks whatever
// the jump changed (a map load and a savestate restore both arrive
// as one large diff). Cells never observed written for their current
// column keep the pre-amendment mirror/clip behaviour, so the
// streaming frontier is handled exactly as in 3.8.
//
// Review P2 amendment: the provider used to compare columns modulo
// the 64-tile ring, which makes a stale ring cell indistinguishable
// from its current occupant once the camera has travelled a full
// ring cycle (origin 33 exposing absolute column 65 in a slot last
// written for column 1). The tracker therefore also records, per
// layer, whether the ring has been observed streaming since its last
// domain reset (LayerTrack::streamed): a slot rewritten for a
// different absolute column, or a first mark outside the load
// frame's 64-column span, proves the ring is reused for new map
// content. The provider then compares absolute columns exactly on
// streamed layers and keeps the modulo comparison only on layers
// that have never streamed (wholesale load — the legitimate
// bounded-map wrap). One residual the tracker cannot close from a
// single frame: at a cold start (first field frame of an epoch —
// boot, or the first field frame after a lifecycle reset, e.g. a
// savestate load) a streamed map's ring is already fully populated,
// so the antipode slot is still trusted until the first streaming
// write proves the layer streams; the first scroll step closes it.
// The lifecycle resets (reset_tracking below) bound that window to
// the first frame(s) of each epoch: provenance never survives from
// an older epoch into it.
struct LayerTrack {
    bool valid = false;
    unsigned screenbase = 0;
    bool tall = false;
    int origin_tx = 0;  // previous frame's ring origin tile
    int abs_tx = 0;     // absolute map column of win_col 0
    int written[64][64];  // [tx][ty] absolute column last written for
    bool known[64][64];
    // Review P2: whether this layer has been observed streaming new
    // map content since its last domain reset (a slot rewritten for
    // a different absolute column, or a first mark outside the load
    // frame's 64-column span). While false the ring is a wholesale
    // load and columns repeat every 64 (legitimate wrap); once true
    // the provider must compare absolute columns exactly.
    bool streamed = false;
    int load_min = 0;  // absolute columns spanned by the load frame
    int load_max = 0;  // (abs_tx - 32 .. abs_tx + 31 at reset)
    // Lifecycle-hold amendment: marks made on a cold frame (no
    // previous VRAM to diff — boot, or the first field frame after
    // a lifecycle reset) are inferences, not observed writes: the
    // cell's content is whatever the game's load path left for the
    // representative column recorded in written[][]. cold[][] flags
    // those cells; cold_whole records whether that cold frame's
    // ring proved to be one whole wrapped map (loaded content in
    // both frontier zones), in which case its cells vouch for their
    // ring repeats too. A real diff re-mark replaces a cold mark
    // with an observed one.
    bool cold[64][64];
    bool cold_whole = false;
};
inline LayerTrack layer_track[4];
inline std::uint8_t prev_vram[65536];
inline bool prev_vram_valid = false;

// Lifecycle reset (board review hold on PR #22, 2026-12-04): the
// tracker's provenance and the previous-VRAM snapshot are only
// meaningful inside one continuous field epoch. A savestate load
// (state_epoch change), leaving the field (battle, menu, transition,
// forced blank) and re-entering, or a scene change underneath the
// same screenbase all start a new epoch — records from the old one
// must not vouch for cells in the new one, and a diff against the
// old scene's VRAM must not mark the new scene's cells. This forgets
// everything; the next field frame re-proves the ring under the
// cold-start rules in track_layers. track_epoch is the last
// state_epoch the tracker itself has seen, so the reset also fires
// when an epoch change is first observed on a field frame (e.g. the
// state was restored while a battle or menu owned the screen).
inline std::uint64_t track_epoch = ~0ull;

inline void reset_tracking() {
    for (auto& track : layer_track) track = LayerTrack{};
    prev_vram_valid = false;
}

// Map identity (task 14 refinement of the hold): a same-mode map
// change that never leaves the field — no transition frame, no
// epoch change, possibly the same screenbase and a small scroll —
// exposes exactly one signal field_view can see: the scene
// record's MAP_ID (u16 at IWRAM 0x2484, the same identity
// battle_view keys its looks on). update_field_view feeds every
// field frame's MAP_ID here; a change resets the tracker before
// that frame's diff is read, so the new map re-proves its ring
// instead of inheriting the old map's records. Screenbase and
// scroll are never treated as map identity.
inline std::uint32_t last_map_id = ~0u;

inline void note_map_id(const std::uint8_t* iwram) {
    if (!iwram) return;
    const std::uint32_t id = read16(iwram, 0x2484);
    if (id != last_map_id) {
        last_map_id = id;
        reset_tracking();
    }
}

// Byte offset of ring cell (tx, ty) — the same addressing entry_at
// uses, without the VRAM read.
inline std::size_t cell_offset(unsigned screenbase, bool tall, int tx,
                               int ty) {
    const unsigned mtx = static_cast<unsigned>(tx) & 63u;
    const unsigned mty = static_cast<unsigned>(ty) & (tall ? 63u : 31u);
    return (screenbase + (mtx >= 32 ? 0x800u : 0u) +
            (tall && mty >= 32 ? 0x1000u : 0u) +
            (((mty & 31u) * 32u + (mtx & 31u)) * 2u)) & 0xFFFFu;
}

inline void track_layers(const gbarecomp::ExtendedViewFrameInfo& frame,
                         const std::uint8_t* vram, std::size_t vram_size) {
    // Savestate epoch change observed on a field frame: forget the
    // old epoch's provenance before this frame's diff is read (see
    // reset_tracking). update_field_view resets on the same signal
    // too; this one covers an epoch change that happened while the
    // field did not own the screen.
    if (frame.state_epoch != track_epoch) {
        track_epoch = frame.state_epoch;
        reset_tracking();
    }
    const auto* io = frame.io;
    const std::uint16_t dispcnt = read16(io, 0x00);
    for (unsigned layer = 0; layer < 4; ++layer) {
        LayerTrack& track = layer_track[layer];
        if (!(dispcnt & (0x100u << layer))) { track.valid = false; continue; }
        const std::uint16_t cnt = read16(io, 0x08 + layer * 2);
        const unsigned size = (cnt >> 14) & 3u;
        if (size != 1u && size != 3u) { track.valid = false; continue; }
        const bool tall = size == 3u;
        const unsigned screenbase = ((cnt >> 8) & 0x1Fu) * 0x800u;
        const unsigned scroll_x = read16(io, 0x10 + layer * 4) & 0x1FFu;
        const int origin = static_cast<int>(scroll_x >> 3);
        bool reset_frame = false;  // this frame (re)loaded the domain
        if (!track.valid || track.screenbase != screenbase ||
            track.tall != tall) {
            // New content domain: forget the old map's records and
            // rebase the absolute frame on this origin.
            std::memset(track.known, 0, sizeof(track.known));
            std::memset(track.cold, 0, sizeof(track.cold));
            track.cold_whole = false;
            track.abs_tx = origin;
            reset_frame = true;
        } else {
            int d = (origin - track.origin_tx) & 63;
            if (d >= 32) d -= 64;
            if (d > 8 || d < -8) {
                // Teleport / map jump: same reset as a domain change.
                std::memset(track.known, 0, sizeof(track.known));
                std::memset(track.cold, 0, sizeof(track.cold));
                track.cold_whole = false;
                track.abs_tx = origin;
                reset_frame = true;
            } else {
                track.abs_tx += d;
            }
        }
        track.valid = true;
        track.screenbase = screenbase;
        track.tall = tall;
        track.origin_tx = origin;
        if (reset_frame) {
            // A fresh content domain: nothing has streamed yet, and
            // the ring spans exactly the 64 absolute columns around
            // the load origin. Later marks outside that span prove
            // the ring is being reused for new columns (streaming).
            track.streamed = false;
            track.load_min = track.abs_tx - 32;
            track.load_max = track.abs_tx + 31;
        }
        // Cold start (prev_vram_valid false: process start, or the
        // first field frame after a lifecycle reset): the scene's
        // VRAM was put there by the game's own boot/load path, but
        // with no previous frame there is no diff to learn from.
        // Every cell is therefore recorded as a COLD mark (see
        // LayerTrack): its content vouches for the representative
        // column it is recorded under — the column the load path
        // left it for — and the provider trusts it for exactly
        // that column, wherever the camera has since travelled.
        // Whether it also vouches for its ring repeats (±64) is
        // the whole-map question below: loaded content in BOTH
        // frontier zones is the mark of a 512-wide room whose ring
        // is the entire map (cold_whole). A streamed map (overworld
        // coast) has an all-zero frontier zone on the unstreamed
        // side, so its cold marks stay exact-only and its frontier
        // repeats keep the mirror, exactly as before this
        // amendment. Later frames all learn from real diffs, and
        // a diff re-mark replaces a cold mark with an observed one.
        // (Before the lifecycle resets, cold trust was rationed
        // per cell by the whole-map test alone; that misjudged
        // bounded maps whose ground layer is sparse in one
        // frontier zone — Drogen's BG2 zeros over BG3 ground are
        // genuine empty cells recorded under their own columns,
        // and mirror-filling them was the EDGE-01 phantom class
        // returning through the cold path.)
        bool cold_whole = false;
        if (!prev_vram_valid) {
            const unsigned rows0 = tall ? 64u : 32u;
            int east_nz = 0, west_nz = 0;
            for (unsigned ty = 0; ty < rows0; ++ty) {
                for (int c = 32; c < 40; ++c) {
                    const std::size_t off = cell_offset(
                        screenbase, tall, (origin + c) & 63,
                        static_cast<int>(ty));
                    if (off + 2 <= vram_size &&
                        (read16(vram, off) & 0x3FFu) != 0) ++east_nz;
                }
                for (int c = -9; c < -2; ++c) {
                    const std::size_t off = cell_offset(
                        screenbase, tall, (origin + c) & 63,
                        static_cast<int>(ty));
                    if (off + 2 <= vram_size &&
                        (read16(vram, off) & 0x3FFu) != 0) ++west_nz;
                }
            }
            cold_whole = east_nz >= 8 && west_nz >= 8;
            track.cold_whole = cold_whole;
        }
        const unsigned rows = tall ? 64u : 32u;
        for (unsigned ty = 0; ty < rows; ++ty) {
            for (unsigned tx = 0; tx < 64u; ++tx) {
                const std::size_t off = cell_offset(screenbase, tall,
                                                    static_cast<int>(tx),
                                                    static_cast<int>(ty));
                if (off + 2 > vram_size || off + 2 > sizeof(prev_vram)) {
                    continue;
                }
                if (prev_vram_valid &&
                    read16(vram, off) == read16(prev_vram, off)) {
                    continue;
                }
                int w = (static_cast<int>(tx) - origin) & 63;
                if (w >= 32) w -= 64;
                const int fresh = track.abs_tx + w;
                if (!reset_frame) {
                    // Streaming proof (review P2): a slot rewritten
                    // for a different absolute column, or a first
                    // mark for a column outside the load frame's
                    // 64-column span, means the ring is being reused
                    // for new map content — this layer streams, so
                    // absolute-column identity must be exact from
                    // here on. Same-column rewrites (tile animation,
                    // a door opening) are not streaming.
                    if (track.known[tx][ty]) {
                        if (track.written[tx][ty] != fresh) track.streamed = true;
                    } else if (fresh < track.load_min || fresh > track.load_max) {
                        track.streamed = true;
                    }
                }
                track.written[tx][ty] = fresh;
                track.known[tx][ty] = true;
                // A mark from a real diff is an observed write; a
                // mark on a cold frame is an inference (above).
                track.cold[tx][ty] = !prev_vram_valid;
            }
        }
    }
    if (vram_size >= sizeof(prev_vram)) {
        std::memcpy(prev_vram, vram, sizeof(prev_vram));
        prev_vram_valid = true;
    }
}

enum class CellProvenance { Unknown, Genuine, Stale };

inline CellProvenance cell_provenance(const LayerLatch& layer,
                                      int win_col, int row) {
    if (!layer.tracked) return CellProvenance::Unknown;
    const int tx = ((static_cast<int>(layer.scroll_x) >> 3) + win_col) & 63;
    const int ty = row & (layer.tall ? 63 : 31);
    if (!layer.known[tx][ty]) return CellProvenance::Unknown;
    const int recorded = layer.written[tx][ty];
    const int current = layer.abs_tx + win_col;
    if (recorded == current) return CellProvenance::Genuine;
    if (layer.streamed) return CellProvenance::Stale;
    // Bounded rings may legitimately repeat. A cold inference without
    // whole-map evidence cannot establish either owner of a repeated slot.
    const bool repeats = layer.cold[tx][ty] ? layer.cold_whole
                                           : ((recorded - current) & 63) == 0;
    return repeats ? CellProvenance::Genuine : CellProvenance::Unknown;
}

inline int tilemap_provider(int bg_index, int hw_x, int screen_y,
                            std::uint16_t* out_entry) {
    const ProviderLatch& latch = provider_latch;
    if (!latch.active || !out_entry || bg_index < 0 || bg_index > 3 ||
        screen_y < 0 || screen_y >= 160 || !latch.vram) {
        return gba::kWsTilemapUnavailable;
    }
    if (hw_x >= 0 && hw_x < static_cast<int>(native_width)) {
        return gba::kWsTilemapUnavailable;  // in-window: not ours
    }
    const bool east_side = hw_x >= static_cast<int>(native_width);
    if (east_side ? !(latch.shown & east) : !(latch.shown & west)) {
        return gba::kWsTilemapUnavailable;  // side is pillarboxed
    }
    // The game's own margin gate: with windows on, a layer WINOUT
    // disables outside the window rectangles stays disabled out here.
    if (latch.windows_active && !(latch.winout & (1u << bg_index))) {
        return gba::kWsTilemapUnavailable;
    }
    const LayerLatch& layer = latch.layers[bg_index];
    if (!layer.present) return gba::kWsTilemapKeepWrapped;  // vanilla wrap
    const int origin_tx = static_cast<int>(layer.scroll_x >> 3);
    const int map_px = static_cast<int>(layer.scroll_x) + hw_x;
    const int map_tile = map_px >= 0 ? map_px / 8 : -((-map_px + 7) / 8);
    const int win_col = map_tile - origin_tx;
    // With sub-tile scroll the first/last native tile extends into the
    // margin. Keep that continuous hardware sample, not a new tile.
    if ((layer.scroll_x & 7u) && win_col == (east_side ? 30 : 0)) {
        return gba::kWsTilemapKeepWrapped;
    }
    const int row = (static_cast<int>(layer.scroll_y) + screen_y) >> 3;
    const std::uint8_t* vram = latch.vram;
    const std::size_t vram_size = latch.vram_size;
    std::uint16_t authored = 0;
    if (layer.authored.lookup(win_col, row, authored)) {
        // Use original field data, including true empty tiles. Keep
        // identical streamed entries; don't reflect from other terrain.
        if (entry_at(layer, vram, vram_size, map_tile, row) == authored)
            return gba::kWsTilemapKeepWrapped;
        *out_entry = authored;
        return gba::kWsTilemapReplace;
    }
    const CellProvenance provenance = cell_provenance(layer, win_col, row);
    if (provenance == CellProvenance::Genuine) {
        return gba::kWsTilemapKeepWrapped;  // Includes genuine empty cells.
    }
    const int wrapped = provenance == CellProvenance::Stale
        ? gba::kWsTilemapUnavailable : gba::kWsTilemapKeepWrapped;
    // A stale slot may be nonzero, but its old owner is neither evidence
    // of a loaded frontier nor a tile we can reflect into another column.
    const auto sample = [&](int col) -> std::uint16_t {
        if (cell_provenance(layer, col, row) == CellProvenance::Stale) {
            return 0;
        }
        return entry_at(layer, vram, vram_size, origin_tx + col, row);
    };
    if (!layer.dense) {
        // Sparse overlay: clip outside the streamed band as before.
        const bool beyond_band = east_side ? win_col >= 32 : win_col <= -3;
        return beyond_band ? gba::kWsTilemapUnavailable : wrapped;
    }
    // Dense ground: mirror-continue around this row's last streamed
    // column. East frontier f = largest loaded column <= 31; the
    // mirror of column w across the edge after f is 2f + 1 - w.
    // West is symmetric (f = smallest loaded column >= -2, mirror
    // 2f - 1 - w).
    if (east_side) {
        if (win_col < 30) return gba::kWsTilemapUnavailable;  // scroll guard
        if (win_col <= 31 &&
            (sample(win_col) & 0x3FFu) != 0) {
            return gba::kWsTilemapKeepWrapped;  // genuine streamed cell
        }
        int f = -1;
        for (int c = 31; c >= 24; --c) {
            if ((sample(c) & 0x3FFu) != 0) {
                f = c;
                break;
            }
        }
        if (f < 0) return gba::kWsTilemapUnavailable;  // nothing to continue
        if (win_col <= 31 && f > win_col) {
            return wrapped;  // Preserve an unknown hole, never a stale tile.
        }
        const int src = 2 * f + 1 - win_col;
        const std::uint16_t e = sample(src);
        if ((e & 0x3FFu) == 0) return gba::kWsTilemapUnavailable;
        *out_entry = static_cast<std::uint16_t>(e ^ 0x0400u);
        return gba::kWsTilemapReplace;
    }
    if (win_col >= 0) return gba::kWsTilemapUnavailable;  // scroll guard
    if (win_col >= -2 &&
        (sample(win_col) & 0x3FFu) != 0) {
        return gba::kWsTilemapKeepWrapped;  // genuine streamed cell
    }
    int f = 100;
    for (int c = -2; c <= 5; ++c) {
        if ((sample(c) & 0x3FFu) != 0) {
            f = c;
            break;
        }
    }
    if (f == 100) return gba::kWsTilemapUnavailable;
    if (win_col >= -2 && f < win_col) {
        return wrapped;  // Preserve an unknown hole, never a stale tile.
    }
    const int src = 2 * f - 1 - win_col;
    const std::uint16_t e = sample(src);
    if ((e & 0x3FFu) == 0) return gba::kWsTilemapUnavailable;
    *out_entry = static_cast<std::uint16_t>(e ^ 0x0400u);
    return gba::kWsTilemapReplace;
}

// Snapshot the per-layer facts the provider needs from this frame.
// Runs in update_field_view right before the frame renders, so the
// provider sees exactly the state the renderer is about to sample —
// a restored state therefore re-proves itself on its first frame.
inline void build_provider_latch(const gbarecomp::ExtendedViewFrameInfo& frame,
                                 const std::uint8_t* vram,
                                 std::size_t vram_size, unsigned shown,
                                 field_map_edges::Memory source = {}) {
    ProviderLatch& latch = provider_latch;
    latch = ProviderLatch{};
    latch.active = true;
    latch.shown = shown;
    latch.vram = vram;
    latch.vram_size = vram_size;
    const auto* io = frame.io;
    const std::uint16_t dispcnt = read16(io, 0x00);
    latch.windows_active = (dispcnt & 0x6000u) != 0;  // WIN0/WIN1 on
    latch.winout = read16(io, 0x4A);
    for (unsigned layer = 0; layer < 4; ++layer) {
        if (!(dispcnt & (0x100u << layer))) continue;
        const std::uint16_t cnt = read16(io, 0x08 + layer * 2);
        const unsigned size = (cnt >> 14) & 3u;
        if (size != 1u && size != 3u) continue;  // 512-wide only
        LayerLatch& out = latch.layers[layer];
        out.present = true;
        out.tall = size == 3u;
        out.screenbase = ((cnt >> 8) & 0x1Fu) * 0x800u;
        out.scroll_x = read16(io, 0x10 + layer * 4) & 0x1FFu;
        out.scroll_y = read16(io, 0x12 + layer * 4) & 0x1FFu;
        constexpr std::uint16_t field_controls[] = {0x4405, 0x4605, 0x4007, 0x4207};
        if (cnt == field_controls[layer]) {
            field_map_edges::prepare(out.authored, source, int(layer), out.scroll_x, out.scroll_y,
                [&](int x, int y) { return entry_at(out, vram, vram_size,
                    int(out.scroll_x >> 3) + x, int(out.scroll_y >> 3) + y); });
        }
        out.dense = band_filled_percent(vram, out.screenbase,
                                        static_cast<int>(out.scroll_x),
                                        out.scroll_y, native_width,
                                        out.tall) >= 60;
        const LayerTrack& track = layer_track[layer];
        out.tracked = track.valid && track.screenbase == out.screenbase &&
                      track.tall == out.tall;
        if (out.tracked) {
            out.abs_tx = track.abs_tx;
            out.streamed = track.streamed;
            out.cold_whole = track.cold_whole;
            out.written = track.written;
            out.known = track.known;
            out.cold = track.cold;
        }
    }
}

// Release the provider globals — only if they are still ours (battle
// and menu install their own the same way and must never be stomped).
inline void drop_provider() {
    provider_latch.active = false;
    if (gba::g_ws_tilemap_provider == &tilemap_provider) {
        gba::g_ws_tilemap_provider = nullptr;
        gba::g_ws_authored_margin_layers = 0;
        gba::clear_read_only_wide_bg_providers();
    }
}

inline void install_provider(const gbarecomp::ExtendedViewFrameInfo& frame,
                             const std::uint8_t* vram, std::size_t vram_size,
                             unsigned shown, field_map_edges::Memory source = {}) {
    build_provider_latch(frame, vram, vram_size, shown, source);
    if (gba::g_ws_tilemap_provider != &tilemap_provider) {
        gba::g_ws_tilemap_provider = &tilemap_provider;
    }
    gba::g_ws_authored_margin_layers = 1;
    gba::publish_read_only_wide_bg_providers(nullptr, true);
}

}  // namespace field_view_v2

inline void update_field_view(const gbarecomp::ExtendedViewFrameInfo* frame) {
    // Hysteresis state: a side may only change after the new decision has
    // held for a few frames in a row. Without it, a decision that flaps
    // (scroll hovering at a threshold, content appearing column by column
    // while walking) shows as flicker on that edge.
    static unsigned published_sides = 0;
    static unsigned pending_sides = 0;
    static unsigned pending_frames = 0;
    static unsigned dropping_sides = 0;
    static unsigned drop_frames = 0;

    // A restored state / soft reset starts a new epoch: yesterday's
    // side decisions must not carry into the new scene — and neither
    // may the frontier tracker's provenance or its previous-VRAM
    // snapshot (board review hold on PR #22).
    static std::uint64_t last_epoch = ~0ull;
    if (frame && frame->state_epoch != last_epoch) {
        last_epoch = frame->state_epoch;
        published_sides = pending_sides = 0;
        pending_frames = 0;
        dropping_sides = 0;
        drop_frames = 0;
        field_view_v2::drop_provider();
        field_view_v2::reset_tracking();
    }

    // While a battle is latched wide, the battle branch owns the
    // margin globals (provider strips instead of pillarbox). The field
    // rules below run unchanged whenever it is not latched.
    if (battle_view::update_battle_view(frame)) {
        published_sides = pending_sides = 0;
        pending_frames = 0;
        dropping_sides = 0;
        drop_frames = 0;
        if (menu_view::latch.active) menu_view::unlatch();
        field_view_v2::drop_provider();
        // The field is not on screen: its tracker epoch ends here,
        // so re-entry re-proves the ring (review hold, PR #22).
        field_view_v2::reset_tracking();
        gba::g_ws_pillarbox = false;
        gba::g_ws_pillarbox_left = false;
        gba::g_ws_pillarbox_right = false;
        gba::g_ws_obj_native_clip =
            frame && frame->view_width > field_view_v2::native_width;
        return;
    }
    // Title / menu family: menu_view owns the margins while its latch
    // holds (mirrored art continuation instead of pillarboxes).
    if (menu_view::update_ui_view(frame)) {
        published_sides = pending_sides = 0;
        pending_frames = 0;
        dropping_sides = 0;
        drop_frames = 0;
        field_view_v2::drop_provider();
        field_view_v2::reset_tracking();  // field epoch ends (above)
        gba::g_ws_pillarbox = false;
        gba::g_ws_pillarbox_left = false;
        gba::g_ws_pillarbox_right = false;
        gba::g_ws_obj_native_clip =
            frame && frame->view_width > field_view_v2::native_width;
        return;
    }
    const bool expanded = frame && frame->view_width > field_view_v2::native_width;
    unsigned sides = 0;
    bool in_field = false;
    if (expanded) {
        const auto* bus = gbarecomp::active_bus();
        sides = field_view_v2::qualify(
            *frame, bus ? bus->iwram_ptr() : nullptr,
            bus ? bus->vram_read_view().data() : nullptr);
        in_field = sides != field_view_v2::not_field;
        if (!in_field) sides = 0;
        if (in_field && field_view_v2::frontier_enabled()) {
            // EDGE-V044: keep the write tracker's history current on
            // every field frame (also while both sides are closed),
            // so the provider can tell genuine loaded cells from
            // stale ring slots whenever a side is open. A map change
            // that never left the field resets the tracker first
            // (note_map_id, above).
            const auto view = bus ? bus->vram_read_view()
                                  : std::span<const std::uint8_t>{};
            if (!view.empty()) {
                field_view_v2::note_map_id(bus ? bus->iwram_ptr()
                                               : nullptr);
                field_view_v2::track_layers(*frame, view.data(),
                                            view.size());
            }
        }
    }
    if (!expanded || !in_field) {
        // Leaving the field (menu, transition, battle, forced blank):
        // box immediately. A field frame where neither side qualifies
        // (sides == 0 from qualify) is NOT this: it is a side loss like
        // any other and takes the debounced drop below — mid-scroll the
        // two sides' streaming dips can overlap for a frame, and boxing
        // at once plus the 5-frame reopen hold was the overworld
        // black-margin flash.
        published_sides = pending_sides = 0;
        pending_frames = 0;
        dropping_sides = 0;
        drop_frames = 0;
        // Leaving the field also ends the tracker epoch (review
        // hold, PR #22): every real scene change passes through a
        // non-field frame like this one (transition, forced blank,
        // menu or battle), so the next field scene — even at the
        // same screenbase and a small scroll offset, where the
        // tracker's own domain reset cannot fire — re-proves its
        // ring instead of inheriting the old scene's records.
        field_view_v2::reset_tracking();
    } else if (published_sides & ~sides) {
        // A side that stops qualifying used to drop at once, but a
        // brief mid-scroll dip (the strip sampler catching a column
        // mid-stream while walking) then needed the full 5-frame
        // reopen hold, so the margin flashed black for the whole
        // walk. Debounce the drop: measured dips run 3 frames at the
        // rig's 2px/frame scroll and the column reload window is
        // ~5-6 frames at play speed, so the drop holds for 6 frames —
        // a dip that recovers never shows, and a real stop still
        // drops quickly. (Leaving the field, forced blank and epoch
        // changes still box immediately, above.)
        const unsigned dropped = published_sides & ~sides;
        if (dropped != dropping_sides) {
            dropping_sides = dropped;
            drop_frames = 1;
        } else if (++drop_frames >= 6) {
            published_sides &= sides;
            pending_sides = sides;
            pending_frames = 0;
            dropping_sides = 0;
            drop_frames = 0;
        }
    } else if (sides == published_sides) {
        pending_sides = sides;
        pending_frames = 0;
        dropping_sides = 0;
        drop_frames = 0;
    } else if (sides == pending_sides) {
        // A recovering decision must not leave a half-spent drop
        // debounce behind: the next dip would inherit it and drop
        // early. (This branch and the else below previously kept
        // dropping_sides/drop_frames untouched.)
        dropping_sides = 0;
        drop_frames = 0;
        if (++pending_frames >= 5) {
            published_sides = sides;
            pending_frames = 0;
        }
    } else {
        pending_sides = sides;
        pending_frames = 1;
        dropping_sides = 0;
        drop_frames = 0;
    }
    const unsigned shown = published_sides;
    // Task 3.8 (b): while a field scene has at least one side open,
    // the frontier provider owns the margin columns (see above). It
    // is rebuilt from the live frame every frame and dropped the
    // moment the field no longer owns the screen, so battle/menu
    // latches and pillarboxed frames never see it.
    if (field_view_v2::frontier_enabled() && expanded && in_field &&
        shown != 0) {
        const auto* bus = gbarecomp::active_bus();
        const auto view = bus ? bus->vram_read_view()
                              : std::span<const std::uint8_t>{};
        if (!view.empty()) {
            field_view_v2::install_provider(*frame, view.data(),
                                              view.size(), shown,
                {{bus->rom_ptr(), bus->rom_size()}, {bus->ewram_ptr(), 0x40000},
                 {bus->iwram_ptr(), 0x8000}});
        } else {
            field_view_v2::drop_provider();
        }
    } else {
        field_view_v2::drop_provider();
    }
    gba::g_ws_pillarbox = expanded && shown == 0;
    gba::g_ws_pillarbox_left = expanded && !(shown & field_view_v2::west);
    gba::g_ws_pillarbox_right = expanded && !(shown & field_view_v2::east);
    gba::g_ws_obj_native_clip = expanded;
}

}  // namespace bof1r
