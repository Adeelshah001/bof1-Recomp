// native_mixer.h — BOF-specific native replacement for the game's own
// mp2k mix loop (SoundMainRAM unrolled loop at IWRAM 0x030054B0).
//
// Why not the framework's mp2k_native_mix: measured A/B failure on this
// driver revision (see agent-docs/PROJECT_MEMORY.md, 2026-12-02) — the
// guest computes each channel's gain inside its own per-pass setup, the
// mix is fragmented into ~5 single-channel passes per tick, and mixing
// goes through an IWRAM staging buffer to a stereo ring pair. This
// implementation instead replicates the guest loop itself, instruction
// for instruction, at the RAM dispatch seam:
//
//   The compiled setup (per-channel prep: gain/pan in fp, phase in r7,
//   step in r4, wave ptr in r3, delta in ip, sample in r6) falls into
//   the loop at 0x030054B0. The loop body is fixed except 48 slot words
//   the setup patches per channel from one of three 6-word templates
//   (ROM table at 0x03005614, step-size classes). Each pass mixes 528
//   samples (66 iterations x 8) of one channel into the staging buffer
//   at 0x030058E0, then exits via 0x030055E8 (reload {r2, r3, sp} from
//   the setup's save cell 0x03005600) to the compiled epilogue at
//   0x030056AC. Semantics + cycle model were validated offline against
//   a full instruction trace: 939/939 bridges bit-exact (registers,
//   flags, per-instruction cycles) — see work/sim_validate.py.
//
// The hook declines (returns 0, interpreter bridge runs the pass
// exactly as before) on anything it cannot prove matches this model:
// unknown slot words, unexpected entry state, wrong mode, re-entry.
//
// Cycle accounting mirrors the reference interpreter (the timing
// oracle): instr_cycle_base + Bus::access_cycles + mul_wait_cycles +
// code_wait fetches, ticked once per loop iteration so IRQ delivery
// lands on a genuine guest state boundary. Device events that fall
// inside a pass in the bridged run (a ~55-60 cycle timer/DMA event
// roughly once per pass) are charged by runtime_tick itself when the
// accumulated cycles cross them, so totals stay in lockstep.
//
// Kill switch: GBARECOMP_BOF1R_NATIVE_MIXER=0 disables the hook,
// =verify installs a predict-only mode (per-pass staging predictions
// scored against the interpreter bridge's actual output; execution is
// never altered), unset = on.

#pragma once

#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>

#include "gba_bus.h"
#include "runtime_arm.h"
#include "runtime_bus_bridge.h"

namespace bof1r::mixer {
namespace detail {

constexpr uint32_t kLoopPc = 0x030054B0u;
constexpr uint32_t kExitPc = 0x030056ACu;   // compiled epilogue entry
constexpr uint32_t kSaveArea = 0x03005600u; // setup's {r2, sl, sp} cell
constexpr uint32_t kIwramBase = 0x03000000u;
constexpr uint32_t kIwramEnd = 0x03008000u;
constexpr uint32_t kMaxSamples = 2112;      // sanity bound (spv is 528)

// Slot templates (ROM 0x03005614, 3 classes x 6 words; pair = words
// 0-1 executed before each MLA, quad = words 2-5 after it).
constexpr uint32_t kTemplates[3][6] = {
    {0xE1A09B49u, 0xE0999086u, 0xE0977004u, 0x508C6006u, 0x51F3C0D1u,
     0x505CC006u},
    {0xE0969BC9u, 0xE08C6006u, 0xE0977004u, 0x51F360D1u, 0xE1F3C0D1u,
     0xE05CC006u},
    {0xE0969BC9u, 0xE0877004u, 0xE0833BA7u, 0xE1D360D0u, 0xE1F3C0D1u,
     0xE05CC006u},
};
// Pair-slot addresses per sample (quad base = pair + 0xC).
constexpr uint32_t kPairAddr[8] = {0x030054B8u, 0x030054DCu, 0x03005500u,
                                   0x03005524u, 0x03005550u, 0x03005574u,
                                   0x03005598u, 0x030055BCu};

enum class Mode { kOff, kVerify, kOn };
inline Mode mode() {
    static const Mode m = [] {
        const char* e = std::getenv("GBARECOMP_BOF1R_NATIVE_MIXER");
        if (e && e[0] == '0' && e[1] == '\0') return Mode::kOff;
        if (e && std::strcmp(e, "verify") == 0) return Mode::kVerify;
        return Mode::kOn;
    }();
    return m;
}

// ARM7TDMI signed-multiply early termination (arm-recomp-core
// mul_wait_cycles, signed variant; formula verified against the
// reference interpreter and the instruction trace).
inline uint32_t mul_wait(uint32_t rs, uint32_t extra) {
    if ((rs & 0xFFFFFF00u) == 0xFFFFFF00u || !(rs & 0xFFFFFF00u))
        return extra + 1;
    if ((rs & 0xFFFF0000u) == 0xFFFF0000u || !(rs & 0xFFFF0000u))
        return extra + 2;
    if ((rs & 0xFF000000u) == 0xFF000000u || !(rs & 0xFF000000u))
        return extra + 3;
    return extra + 4;
}

struct Flags {
    bool n, z, c, v;
    bool cond(uint32_t cd) const {
        switch (cd) {
            case 0x0: return z;
            case 0x1: return !z;
            case 0x5: return !n;
            default: return true;  // AL
        }
    }
    void set_add(uint32_t a, uint32_t b, uint32_t r) {
        n = (r >> 31) != 0; z = (r == 0);
        c = (a + b) < a || (static_cast<uint64_t>(a) + b) > 0xFFFFFFFFull;
        v = ((a ^ r) & (b ^ r)) & 0x80000000u;
    }
    void set_sub(uint32_t a, uint32_t b, uint32_t r) {
        n = (r >> 31) != 0; z = (r == 0);
        c = a >= b;
        v = ((a ^ b) & (a ^ r)) & 0x80000000u;
    }
};

struct Ctx {
    gba::GbaBus& bus;
    uint32_t r[16];
    Flags f;
    int cls;
    uint32_t cwS, cwN;        // code_wait in the loop's region (IWRAM: 0)
    uint32_t cwDstS, cwDstN;  // code_wait at the exit target
    uint32_t cyc = 0;         // cycles accumulated this iteration

    uint32_t access(uint32_t addr, uint8_t width, bool seq) {
        return bus.access_cycles(addr, width, seq);
    }
    int8_t ldrsb(uint32_t addr) {
        return static_cast<int8_t>(bus.read8(addr));
    }
    // One slot word (pair/quad member), with its condition + cost.
    void slot(uint32_t w) {
        if (!f.cond(w >> 28)) { cyc += 1 + cwS; return; }
        uint32_t* R = r;
        switch (w) {
            case 0xE1A09B49u:  // asr sb, sb, #22
                R[9] = static_cast<uint32_t>(static_cast<int32_t>(R[9]) >> 22);
                cyc += 1 + cwS; break;
            case 0xE0999086u: {  // adds sb, sb, r6, lsl #1
                uint32_t a = R[9], b = R[6] << 1;
                R[9] = a + b; f.set_add(a, b, R[9]); cyc += 1 + cwS; break; }
            case 0xE0969BC9u: {  // adds sb, r6, sb, asr #23
                uint32_t a = R[6],
                         b = static_cast<uint32_t>(static_cast<int32_t>(R[9]) >> 23);
                R[9] = a + b; f.set_add(a, b, R[9]); cyc += 1 + cwS; break; }
            case 0xE08C6006u:  // add r6, ip, r6
                R[6] = R[12] + R[6]; cyc += 1 + cwS; break;
            case 0xE0977004u: {  // adds r7, r7, r4
                uint32_t a = R[7], b = R[4];
                R[7] = a + b; f.set_add(a, b, R[7]); cyc += 1 + cwS; break; }
            case 0xE0877004u:  // add r7, r7, r4
                R[7] += R[4]; cyc += 1 + cwS; break;
            case 0x508C6006u:  // addpl r6, ip, r6
                R[6] = R[12] + R[6]; cyc += 1 + cwS; break;
            case 0x505CC006u: {  // subspl ip, ip, r6
                uint32_t a = R[12], b = R[6];
                R[12] = a - b; f.set_sub(a, b, R[12]); cyc += 1 + cwS; break; }
            case 0xE05CC006u: {  // subs ip, ip, r6
                uint32_t a = R[12], b = R[6];
                R[12] = a - b; f.set_sub(a, b, R[12]); cyc += 1 + cwS; break; }
            case 0xE0833BA7u:  // add r3, r3, r7, lsr #23
                R[3] += R[7] >> 23; cyc += 1 + cwS; break;
            case 0x51F360D1u: case 0xE1F3C0D1u: case 0x51F3C0D1u:
            case 0xE1D360D0u: {  // ldrsb rd, [r3, #imm]{,!}
                uint32_t rd = (w >> 12) & 0xF;
                uint32_t imm = (((w >> 8) & 0xF) << 4) | (w & 0xF);
                uint32_t ea = R[3] + imm;
                R[rd] = static_cast<uint32_t>(static_cast<int32_t>(ldrsb(ea)));
                if ((w >> 21) & 1) R[3] = ea;
                cyc += 2 + access(ea, 1, false) + cwN; break; }
            default: break;  // unreachable: slots are pre-validated
        }
    }
    void pair() { slot(kTemplates[cls][0]); slot(kTemplates[cls][1]); }
    void quad() {
        slot(kTemplates[cls][2]); slot(kTemplates[cls][3]);
        slot(kTemplates[cls][4]); slot(kTemplates[cls][5]);
    }
    void ldm_staging(bool mid) {
        // ldm r5, {r0, r1, sl, lr} (no writeback)
        uint32_t base = r[5];
        cyc += 2 + cwN;
        const int regs[4] = {0, 1, 10, 14};
        for (int i = 0; i < 4; ++i) {
            cyc += access(base + 4 * i, 4, i != 0);
            r[regs[i]] = bus.read32(base + 4 * i);
        }
        (void)mid;
    }
    void stm_staging() {
        // stm r5!, {r0, r1, sl, lr}
        uint32_t base = r[5];
        cyc += 1 + cwN;
        const int regs[4] = {0, 1, 10, 14};
        for (int i = 0; i < 4; ++i) {
            cyc += access(base + 4 * i, 4, i != 0);
            bus.write32(base + 4 * i, r[regs[i]]);
        }
        r[5] = base + 16;
    }
    void mul(bool al) {
        if (!al && f.z) { cyc += 1 + cwS; return; }
        cyc += 1 + mul_wait(r[12], 0) + cwN;
        r[9] = r[7] * r[12];
    }
    void mla(int t) {
        if (f.z) { cyc += 1 + cwS; return; }
        cyc += 1 + mul_wait(r[9], 1) + cwN;
        r[t] = r[11] * r[9] + r[t];
    }
    void bic() {
        r[7] &= ~static_cast<uint32_t>(static_cast<int32_t>(r[2]) >> 1);
        cyc += 1 + cwS;
    }
    void sample(int t, bool first) {
        mul(first);
        pair();
        mla(t);
        quad();
    }
    // One 8-sample iteration. Returns true while the loop continues.
    bool iteration() {
        cyc = 0;
        const int T4[4] = {0, 1, 10, 14};
        ldm_staging(false);
        sample(T4[0], true);
        for (int k = 1; k < 4; ++k) { bic(); sample(T4[k], false); }
        bic();
        stm_staging();
        ldm_staging(true);
        sample(T4[0], false);
        for (int k = 1; k < 4; ++k) { bic(); sample(T4[k], false); }
        bic();
        stm_staging();
        uint32_t a = r[8];
        r[8] = a - 8;
        f.set_sub(a, 8, r[8]);
        cyc += 1 + cwS;                       // subs
        bool taken = static_cast<int32_t>(r[8]) > 0;
        cyc += taken ? (3 + cwS + cwN + cwS)  // bgt back to kLoopPc
                     : (1 + cwS);             // bgt not taken
        return taken;
    }
};

// Identify the template class from the live slot words; -1 if the
// slots are not exactly one known template (decline).
inline int classify_slots(gba::GbaBus& bus) {
    uint32_t got[48];
    int n = 0;
    for (int s = 0; s < 8; ++s) {
        uint32_t pa = kPairAddr[s];
        got[n++] = bus.read32(pa);
        got[n++] = bus.read32(pa + 4);
        uint32_t qa = pa + 0xC;
        for (int k = 0; k < 4; ++k) got[n++] = bus.read32(qa + 4 * k);
    }
    for (int c = 0; c < 3; ++c) {
        bool ok = true;
        for (int s = 0; s < 8 && ok; ++s) {
            if (got[s * 6 + 0] != kTemplates[c][0] ||
                got[s * 6 + 1] != kTemplates[c][1])
                ok = false;
            for (int k = 0; k < 4; ++k)
                if (got[s * 6 + 2 + k] != kTemplates[c][2 + k]) ok = false;
        }
        if (ok) return c;
    }
    return -1;
}

// Validate the entry state shared by on/verify paths. On success fills
// cls + iterations and returns true.
inline bool validate_entry(gba::GbaBus& bus, int& cls, uint32_t& iters) {
    uint32_t mode_bits = g_cpu.cpsr & 0x1Fu;
    if (mode_bits != 0x10u && mode_bits != 0x1Fu) return false;
    uint32_t samples = g_cpu.R[8];
    if (samples < 1 || samples > kMaxSamples) return false;
    iters = (samples + 7) / 8;
    uint32_t r5 = g_cpu.R[5];
    if ((r5 & 3u) || r5 < kIwramBase || r5 >= kIwramEnd ||
        iters * 32 > kIwramEnd - r5)
        return false;
    cls = classify_slots(bus);
    return cls >= 0;
}

inline void load_state(Ctx& x) {
    for (int i = 0; i < 16; ++i) x.r[i] = g_cpu.R[i];
    uint32_t cp = g_cpu.cpsr;
    x.f.n = (cp >> 31) & 1; x.f.z = (cp >> 30) & 1;
    x.f.c = (cp >> 29) & 1; x.f.v = (cp >> 28) & 1;
}
inline void store_state(Ctx& x, uint32_t next_pc) {
    for (int i = 0; i < 15; ++i) g_cpu.R[i] = x.r[i];
    g_cpu.R[15] = next_pc;
    uint32_t cp = g_cpu.cpsr & ~0xF0000000u;
    cp |= (x.f.n ? 0x80000000u : 0) | (x.f.z ? 0x40000000u : 0) |
          (x.f.c ? 0x20000000u : 0) | (x.f.v ? 0x10000000u : 0);
    g_cpu.cpsr = cp;
}

// ── verify mode ─────────────────────────────────────────────────────
inline std::vector<uint8_t> g_pred_staging;
inline uint32_t g_pred_r5 = 0;
inline bool g_pred_valid = false;
inline unsigned long long g_scored = 0, g_perfect = 0, g_diff_bytes = 0;
inline unsigned long long g_dropped = 0;
inline unsigned long long g_last_dispatch_cycles = 0;

inline void verify_score(gba::GbaBus& bus) {
    if (!g_pred_valid) return;
    g_pred_valid = false;
    // A frame-sized cycle gap since the predicting dispatch means a
    // tick boundary intervened: the compiled copy-out consumed the
    // staging buffer and the next tick reset it, so the prediction is
    // no longer observable. Drop it unscored (the hook-on state-hash
    // A/B gate covers those passes end-to-end).
    if (g_runtime_cycles - g_last_dispatch_cycles > 100000) {
        ++g_dropped;
        return;
    }
    ++g_scored;
    std::size_t diff = 0, first = 0;
    for (std::size_t i = 0; i < g_pred_staging.size(); ++i) {
        if (bus.read8(g_pred_r5 + static_cast<uint32_t>(i)) !=
            g_pred_staging[i]) {
            if (!diff) first = i;
            ++diff;
        }
    }
    g_diff_bytes += diff;
    if (!diff) ++g_perfect;
    else
        // Scored diffs are expected when a long stretch of compiled
        // code runs between the predicted pass and the next dispatch
        // (segment copy-out / scalar-path segments transform the
        // staging): on title + battle captures every diffed pass had
        // an inter-dispatch gap >= 23K cycles vs <= 14K for all
        // perfect passes. The hook-on state-hash A/B gate is the
        // arbiter for those passes.
        std::fprintf(stderr,
                     "[mixverify2] pass %llu: %zu/%zu staging bytes "
                     "differ (first at +%zu, gap %llu)\n",
                     g_scored, diff, g_pred_staging.size(), first,
                     static_cast<unsigned long long>(
                         g_runtime_cycles - g_last_dispatch_cycles));
    if (g_scored % 500 == 0)
        std::fprintf(stderr,
                     "[mixverify2] scored %llu passes: %llu perfect, %llu "
                     "diff bytes total, %llu boundary-dropped\n",
                     g_scored, g_perfect, g_diff_bytes, g_dropped);
}

inline bool g_in_hook = false;
inline unsigned long long g_handled = 0, g_declined = 0;

inline int ram_dispatch_hook(uint32_t pc, int thumb) {
    if (pc != kLoopPc || thumb) return 0;
    if (g_in_hook) return 0;
    gba::GbaBus* bus = gbarecomp::active_bus();
    if (!bus) return 0;
    g_in_hook = true;
    struct Guard { ~Guard() { g_in_hook = false; } } guard;

    if (mode() == Mode::kVerify) {
        verify_score(*bus);
        g_last_dispatch_cycles = g_runtime_cycles;
    }

    int cls = -1;
    uint32_t iters = 0;
    if (!validate_entry(*bus, cls, iters)) {
        ++g_declined;
        return 0;
    }

    Ctx x{*bus};
    x.cls = cls;
    x.cwS = bus->code_wait(kLoopPc, false, true);
    x.cwN = bus->code_wait(kLoopPc, false, false);
    x.cwDstS = bus->code_wait(kExitPc, false, true);
    x.cwDstN = bus->code_wait(kExitPc, false, false);
    load_state(x);
    const uint32_t r5_entry = x.r[5];
    const uint32_t span = iters * 32;

    if (mode() == Mode::kVerify) {
        // Predict on live memory, then restore the staging span so the
        // interpreter bridge performs the real pass; score it at the
        // next dispatch.
        std::vector<uint8_t> before(span);
        for (uint32_t i = 0; i < span; ++i) before[i] = bus->read8(r5_entry + i);
        for (uint32_t i = 0; i < iters; ++i) x.iteration();
        // exit sequence (register effects only matter for prediction
        // completeness; staging is the scored output)
        x.r[12] = kSaveArea;
        x.r[2] = bus->read32(kSaveArea);
        x.r[3] = bus->read32(kSaveArea + 4);
        x.r[13] = bus->read32(kSaveArea + 8);
        g_pred_staging.assign(span, 0);
        for (uint32_t i = 0; i < span; ++i)
            g_pred_staging[i] = bus->read8(r5_entry + i);
        for (uint32_t i = 0; i < span; ++i) bus->write8(r5_entry + i, before[i]);
        g_pred_r5 = r5_entry;
        g_pred_valid = true;
        return 0;
    }

    // Authoritative path: run the pass, ticking at iteration
    // boundaries (genuine guest states) so IRQ delivery stays exact.
    for (uint32_t i = 0; i < iters; ++i) {
        bool taken = x.iteration();
        uint32_t next_pc = taken ? kLoopPc : 0x030055E8u;
        if (!taken) {
            // Exit: add ip, pc, #0x10 / ldm ip, {r2, r3, sp} / b exit.
            x.cyc += 1 + x.cwS;
            x.r[12] = kSaveArea;
            x.cyc += 2 + x.cwN;
            x.cyc += x.access(kSaveArea, 4, false);
            x.r[2] = bus->read32(kSaveArea);
            x.cyc += x.access(kSaveArea + 4, 4, true);
            x.r[3] = bus->read32(kSaveArea + 4);
            x.cyc += x.access(kSaveArea + 8, 4, true);
            x.r[13] = bus->read32(kSaveArea + 8);
            x.cyc += 3 + x.cwS + x.cwDstN + x.cwDstS;
            next_pc = kExitPc;
        }
        store_state(x, next_pc);
        runtime_tick(x.cyc);
        load_state(x);
        if (g_cpu.R[15] != next_pc) {
            // An IRQ redirected execution at the boundary; g_cpu is
            // the authoritative state now — hand it back untouched.
            ++g_handled;
            return 1;
        }
        if (!taken) break;
    }
    ++g_handled;
    return 1;
}

}  // namespace detail

// Install the dispatch hook unless the kill switch is set. Call once,
// before gbarecomp::run_game (the runtime clears the hook when a run
// returns, so this arms exactly the upcoming run).
inline void install() {
    if (detail::mode() == detail::Mode::kOff) return;
    g_runtime_ram_dispatch_hook = &detail::ram_dispatch_hook;
    if (detail::mode() == detail::Mode::kVerify) {
        std::setvbuf(stderr, nullptr, _IOLBF, 0);
        std::fprintf(stderr, "[mixverify2] BOF-specific mixer VERIFY mode "
                             "(predict-only; execution unchanged)\n");
    } else {
        std::fprintf(stderr, "[mixer] BOF-specific native mixer on\n");
    }
}

}  // namespace bof1r::mixer
