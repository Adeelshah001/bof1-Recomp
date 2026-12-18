static constexpr const char local_shim[] = R"BOFC(
// overlay_runtime_arm.h — the Stage-2 overlay shim.
//
// A runtime-recompiled overlay .c includes THIS instead of "runtime_arm.h".
// The generated function body is byte-identical to the static corpus — it
// still says `g_cpu.R[15] = ...`, `runtime_tick(...)`, `bus_read_u32(...)`,
// etc. The only difference is the prelude: here, `g_cpu` is a macro for
// `(*g_ovl->cpu)` and every runtime_*/bus_*/arm_* name is a static-inline
// thunk that forwards through the GbaOverlayCallbacks the host installed at
// overlay_init(). So the DLL has ZERO unresolved host symbols, yet mutates
// the host's real CPU state through the pointer.
//
// Identical body + identical semantics is exactly what makes a healed run's
// per-instruction fingerprint ring byte-identical to the static build.




#ifndef UINT32_MAX
typedef unsigned char uint8_t; typedef signed char int8_t;
typedef unsigned short uint16_t; typedef signed short int16_t;
typedef unsigned int uint32_t; typedef signed int int32_t;
typedef unsigned long long uint64_t; typedef signed long long int64_t;
#define UINT32_MAX 0xffffffffu
#endif


// overlay_abi.h — the ONLY contract between the host exe and a
// runtime-compiled overlay DLL (Stage-2 self-healing recompiler).
//
// A dispatch miss → emit that one function's C → gcc → DLL → LoadLibrary.
// The DLL has ZERO unresolved host symbols: at load it is handed a
// GbaOverlayCallbacks* via the exported overlay_init(), holding a pointer
// to the host's g_cpu and one function pointer per runtime/bus/arm ABI
// symbol the generated code may call. This is the psxrecomp model — it
// avoids exporting g_cpu (a DATA symbol) from the exe, whose MinGW data
// auto-import is unreliable and would be catastrophic if silently wrong.
//
// VERSIONING: GBA_OVERLAY_ABI_VERSION gates every load. Bump it on ANY
// change to this struct OR to ArmCpuState's layout (runtime_arm_types.h) —
// a cached DLL built against a different ABI is rejected (FreeLibrary +
// delete + recompile). The struct is APPEND-ONLY: never reorder or remove.




#ifndef UINT32_MAX
typedef unsigned char uint8_t; typedef signed char int8_t;
typedef unsigned short uint16_t; typedef signed short int16_t;
typedef unsigned int uint32_t; typedef signed int int32_t;
typedef unsigned long long uint64_t; typedef signed long long int64_t;
#define UINT32_MAX 0xffffffffu
#endif




// runtime_arm_types.h — POD types + bit/constant macros shared by the
// recompiler ABI surface (runtime_arm.h) AND the Stage-2 self-healing
// overlay shim (src/runtime/overlay_runtime_arm.h, overlay_abi.h).
//
// This header carries ONLY plain types and #defines — NO `extern g_cpu`,
// NO function declarations, NO inline functions. That separation is what
// lets the overlay shim `#define g_cpu (*g_ovl->cpu)` and provide its own
// thunks without colliding with runtime_arm.h's real declarations.
//
// ArmCpuState's layout is a hard cross-module contract: a runtime-compiled
// overlay DLL reads/writes the host exe's `g_cpu` through a pointer in the
// callbacks struct, so both sides MUST agree on this struct byte-for-byte.
// Keeping it here (single source of truth) is deliberate — never duplicate it.




#ifndef UINT32_MAX
typedef unsigned char uint8_t; typedef signed char int8_t;
typedef unsigned short uint16_t; typedef signed short int16_t;
typedef unsigned int uint32_t; typedef signed int int32_t;
typedef unsigned long long uint64_t; typedef signed long long int64_t;
#define UINT32_MAX 0xffffffffu
#endif


#ifdef __cplusplus
extern "C" {
#endif

// Bank indexes match armv4t::BankedSlot — User=0, FIQ=1, IRQ=2,
// Supervisor=3, Abort=4, Undefined=5.
#define ARM_BANK_USER       0u
#define ARM_BANK_FIQ        1u
#define ARM_BANK_IRQ        2u
#define ARM_BANK_SUPERVISOR 3u
#define ARM_BANK_ABORT      4u
#define ARM_BANK_UNDEFINED  5u
#define ARM_BANK_COUNT      6u

typedef struct ArmCpuState {
    uint32_t R[16];
    uint32_t cpsr;

    // Banked storage. SPSR for User/System is undefined and unused.
    uint32_t banked_sp[ARM_BANK_COUNT];
    uint32_t banked_lr[ARM_BANK_COUNT];
    uint32_t banked_spsr[ARM_BANK_COUNT];

    // R8..R12 have a parallel bank for FIQ. The active values live
    // in R[8..12]; the inactive bank is mirrored here.
    uint32_t r8_12_user[5];
    uint32_t r8_12_fiq[5];
} ArmCpuState;

// CSR-bit constants follow ARM ARM A2.5.
#define CPSR_N_BIT (1u << 31)
#define CPSR_Z_BIT (1u << 30)
#define CPSR_C_BIT (1u << 29)
#define CPSR_V_BIT (1u << 28)
#define CPSR_I_BIT (1u <<  7)
#define CPSR_F_BIT (1u <<  6)
#define CPSR_T_BIT (1u <<  5)

// Always-on structured execution trace kinds.
#define RUNTIME_TRACE_DISPATCH  1u
#define RUNTIME_TRACE_EXCHANGE  2u
#define RUNTIME_TRACE_SWI       3u
#define RUNTIME_TRACE_MEM_WRITE 4u
#define RUNTIME_TRACE_BRANCH    5u
#define RUNTIME_TRACE_IRQ       6u
// RUNTIME_TRACE_CALL aux values:
//   1 push, 2 top-frame return, 3 no match, 4 cancel, 5 non-local return.
#define RUNTIME_TRACE_CALL      7u
#define RUNTIME_TRACE_MEM_READ  8u

typedef struct RuntimeTraceEntry {
    uint32_t seq;
    uint64_t cycles;  // cumulative guest cycles at the moment of this event
    uint32_t kind;
    uint32_t pc;
    uint32_t cpsr;
    uint32_t addr;
    uint32_t value;
    uint32_t aux;
    uint32_t r0;
    uint32_t r1;
    uint32_t r2;
    uint32_t r3;
    uint32_t r4;
    uint32_t r5;
    uint32_t r12;
    uint32_t r13;
    uint32_t r14;
} RuntimeTraceEntry;

// GBA bus wait states, read directly by generated code for the fetch cost
// of each instruction and owned by the concrete bus (one per machine). Every
// entry is the number of wait cycles on top of the single base bus cycle of
// one access in region `addr >> 24`, the same convention as mGBA's
// waitstates tables: n = non-sequential, s = sequential, 16/32 = access
// width. ROM/SRAM entries follow WAITCNT, EWRAM follows the internal memory
// control register; the rest are fixed by the bus widths.
typedef struct RuntimeWaitTable {
    uint8_t n16[16];
    uint8_t s16[16];
    uint8_t n32[16];
    uint8_t s32[16];
    uint32_t prefetch;           // WAITCNT bit 14: GamePak prefetch buffer on
    uint32_t last_prefetched_pc; // prefetch-buffer model state (see bus)
} RuntimeWaitTable;

typedef struct RuntimeFpEntry {
    unsigned long long cycles;  // cumulative guest cycles BEFORE this instruction
    uint32_t pc;
    uint32_t cpsr;
    uint32_t r[16];
} RuntimeFpEntry;

#ifdef __cplusplus
}  // extern "C"
#endif


// Byte verification diagnostics: addr is the first differing guest byte,
// value is its live value and aux is the AOT template's expected value.
#define RUNTIME_TRACE_CODE_MISMATCH 9u


#ifdef __cplusplus
extern "C" {
#endif

#define GBA_OVERLAY_ABI_VERSION 7u

typedef struct GbaOverlayCallbacks {
    uint32_t abi_version;  // must equal GBA_OVERLAY_ABI_VERSION

    // ── Host global state (shared by pointer, never copied) ──
    ArmCpuState*        cpu;                 // &g_cpu
    unsigned*           runtime_insn_trace;  // &g_runtime_insn_trace
    unsigned long long* runtime_cycles;      // &g_runtime_cycles
    uint32_t*           runtime_break_pc;    // &g_runtime_break_pc

    // ── Bus ──
    uint32_t (*bus_read_u32)(uint32_t addr);
    uint16_t (*bus_read_u16)(uint32_t addr);
    uint8_t  (*bus_read_u8)(uint32_t addr);
    void     (*bus_write_u32)(uint32_t addr, uint32_t val);
    void     (*bus_write_u16)(uint32_t addr, uint16_t val);
    void     (*bus_write_u8)(uint32_t addr, uint8_t val);

    // ── Condition / shifter / flags ──
    int      (*arm_cond_passes)(unsigned cond);
    uint32_t (*arm_shift_lsl)(uint32_t v, uint32_t n, int set_carry);
    uint32_t (*arm_shift_lsr)(uint32_t v, uint32_t n, int set_carry);
    uint32_t (*arm_shift_asr)(uint32_t v, uint32_t n, int set_carry);
    uint32_t (*arm_shift_ror)(uint32_t v, uint32_t n, int set_carry);
    void     (*arm_set_nz)(uint32_t result);
    void     (*arm_set_nzc_logic)(uint32_t result, uint32_t shifter_carry);
    void     (*arm_set_nzcv_add)(uint32_t a, uint32_t b, uint32_t result);
    void     (*arm_set_nzcv_adc)(uint32_t a, uint32_t b, uint32_t c_in, uint32_t result);
    void     (*arm_set_nzcv_sub)(uint32_t a, uint32_t b, uint32_t result);
    void     (*arm_set_nzcv_sbc)(uint32_t a, uint32_t b, uint32_t c_in, uint32_t result);

    // ── Dispatch / call-return ──
    void     (*runtime_dispatch)(uint32_t target_pc);
    void     (*runtime_dispatch_with_exchange)(uint32_t target_pc);
    void     (*runtime_call_push_return)(uint32_t return_pc);
    int      (*runtime_call_should_return)(uint32_t target_pc);
    void     (*runtime_call_cancel_return)(uint32_t return_pc);

    // ── Timing / scheduling ──
    void     (*runtime_tick)(uint32_t cycles);
    int      (*runtime_should_yield)(void);   // bool in C++; int is layout-compatible
    uint32_t (*runtime_mem_cycles)(uint32_t addr, uint32_t width, uint32_t sequential);
    uint32_t (*runtime_mul_cycles)(uint32_t rs_value, uint32_t signed_variant, uint32_t extra);

    // ── Exceptions / PSR / mode ──
    void     (*runtime_swi)(uint32_t swi_imm);
    void     (*runtime_irq)(uint32_t return_address);
    uint32_t (*runtime_mrs_cpsr)(void);
    uint32_t (*runtime_mrs_spsr)(void);
    void     (*runtime_msr_cpsr)(uint32_t value, uint32_t mask);
    void     (*runtime_msr_spsr)(uint32_t value, uint32_t mask);
    uint32_t (*runtime_read_user_reg)(uint32_t reg);
    void     (*runtime_write_user_reg)(uint32_t reg, uint32_t value);
    void     (*runtime_exception_return)(uint32_t new_pc);
    void     (*runtime_restore_cpsr_from_spsr)(void);

    // ── Instrumentation ──
    void     (*runtime_insn_fp)(void);
    void     (*runtime_trace_event)(uint32_t kind, uint32_t pc, uint32_t addr,
                                    uint32_t value, uint32_t aux);
    void     (*runtime_unimplemented_op)(const char* op_name, uint32_t pc);

    // APPEND new members BELOW this line only; bump GBA_OVERLAY_ABI_VERSION.

    // ── ABI v2 ── the recompiler emits a function-entry hook call into every
    // generated prologue (emit_function.cpp); the overlay body references the
    // host's g_runtime_fn_entry_hook through this pointer (NULL hook = skipped).
    void (**runtime_fn_entry_hook)(uint32_t entry_pc);  // &g_runtime_fn_entry_hook
    void (*runtime_idle_backedge)(uint32_t header_pc);

    // ABI v4: handling function-entry hook used by generic Stage-2 overlay
    // bodies. The callback receives and mutates the shared cpu pointer above.
    int (*gba_mod_function_entry)(uint32_t entry_pc, int thumb,
                                  ArmCpuState* cpu);

    // ABI v5: generated bodies gate diagnostic trace calls before crossing the
    // host callback boundary.
    unsigned* runtime_trace_enabled;

    // ABI v6: opcode-fetch wait states + GamePak prefetch. The host's live
    // table (&g_runtime_waits), read in place, never copied.
    RuntimeWaitTable* runtime_waits;
    uint32_t (*runtime_exception_return_refill)(uint32_t target_pc);
    uint32_t (*runtime_prefetch_stall_delta)(uint32_t wait, uint32_t pc,
                                             uint32_t thumb);

    // ABI v7: values generated bodies already read. The resume PC lets a
    // mid-function entry continue where the interrupt left it, and the RAM
    // base anchors the native RAM-copy guards. Both are shared in place.
    uint32_t* runtime_resume_pc;
    uint32_t* runtime_native_ram_base;
} GbaOverlayCallbacks;

// Exported by every overlay DLL:
//   uint32_t overlay_abi(void);                       — returns the ABI version
//   void     overlay_init(const GbaOverlayCallbacks*); — stores the callbacks
//   void     func_XXXXXXXX(void);                      — the recompiled function

#ifdef __cplusplus
}  // extern "C"
#endif


// Installed once per DLL by overlay_init() (the overlay .c defines it).
extern const GbaOverlayCallbacks* g_ovl;

// The host register file, reached through the callbacks pointer. Generated
// code reads/writes g_cpu.R[...] / g_cpu.cpsr exactly as in the static build.
#define g_cpu (*g_ovl->cpu)
#define g_runtime_insn_trace (*g_ovl->runtime_insn_trace)
#define g_runtime_cycles (*g_ovl->runtime_cycles)
#define g_runtime_break_pc (*g_ovl->runtime_break_pc)
#define g_runtime_resume_pc (*g_ovl->runtime_resume_pc)
#define g_runtime_native_ram_base (*g_ovl->runtime_native_ram_base)
#define g_runtime_fn_entry_hook (*g_ovl->runtime_fn_entry_hook)
#define g_runtime_trace_enabled (*g_ovl->runtime_trace_enabled)
#define g_runtime_waits (*g_ovl->runtime_waits)

// CPSR flag accessors (generated code uses cpsr_c for ADC/SBC carry-in).
static inline uint32_t cpsr_n(void) { return (g_ovl->cpu->cpsr & CPSR_N_BIT) ? 1u : 0u; }
static inline uint32_t cpsr_z(void) { return (g_ovl->cpu->cpsr & CPSR_Z_BIT) ? 1u : 0u; }
static inline uint32_t cpsr_c(void) { return (g_ovl->cpu->cpsr & CPSR_C_BIT) ? 1u : 0u; }
static inline uint32_t cpsr_v(void) { return (g_ovl->cpu->cpsr & CPSR_V_BIT) ? 1u : 0u; }

// ── Bus ──
static inline uint32_t bus_read_u32(uint32_t a) { return g_ovl->bus_read_u32(a); }
static inline uint16_t bus_read_u16(uint32_t a) { return g_ovl->bus_read_u16(a); }
static inline uint8_t  bus_read_u8 (uint32_t a) { return g_ovl->bus_read_u8(a); }
static inline void bus_write_u32(uint32_t a, uint32_t v) { g_ovl->bus_write_u32(a, v); }
static inline void bus_write_u16(uint32_t a, uint16_t v) { g_ovl->bus_write_u16(a, v); }
static inline void bus_write_u8 (uint32_t a, uint8_t  v) { g_ovl->bus_write_u8(a, v); }

// ── Condition / shifter / flags ──
static inline int arm_cond_passes(unsigned c) { return g_ovl->arm_cond_passes(c); }
static inline uint32_t arm_shift_lsl(uint32_t v, uint32_t n, int sc) { return g_ovl->arm_shift_lsl(v, n, sc); }
static inline uint32_t arm_shift_lsr(uint32_t v, uint32_t n, int sc) { return g_ovl->arm_shift_lsr(v, n, sc); }
static inline uint32_t arm_shift_asr(uint32_t v, uint32_t n, int sc) { return g_ovl->arm_shift_asr(v, n, sc); }
static inline uint32_t arm_shift_ror(uint32_t v, uint32_t n, int sc) { return g_ovl->arm_shift_ror(v, n, sc); }
static inline void arm_set_nz(uint32_t r) { g_ovl->arm_set_nz(r); }
static inline void arm_set_nzc_logic(uint32_t r, uint32_t sc) { g_ovl->arm_set_nzc_logic(r, sc); }
static inline void arm_set_nzcv_add(uint32_t a, uint32_t b, uint32_t r) { g_ovl->arm_set_nzcv_add(a, b, r); }
static inline void arm_set_nzcv_adc(uint32_t a, uint32_t b, uint32_t ci, uint32_t r) { g_ovl->arm_set_nzcv_adc(a, b, ci, r); }
static inline void arm_set_nzcv_sub(uint32_t a, uint32_t b, uint32_t r) { g_ovl->arm_set_nzcv_sub(a, b, r); }
static inline void arm_set_nzcv_sbc(uint32_t a, uint32_t b, uint32_t ci, uint32_t r) { g_ovl->arm_set_nzcv_sbc(a, b, ci, r); }

// ── Dispatch / call-return ──
static inline void runtime_dispatch(uint32_t pc) { g_ovl->runtime_dispatch(pc); }
static inline int gba_mod_function_entry(uint32_t pc, int thumb,
                                         ArmCpuState* cpu) {
    return g_ovl->gba_mod_function_entry(pc, thumb, cpu);
}
static inline void runtime_dispatch_with_exchange(uint32_t pc) { g_ovl->runtime_dispatch_with_exchange(pc); }
static inline void runtime_call_push_return(uint32_t pc) { g_ovl->runtime_call_push_return(pc); }
static inline int  runtime_call_should_return(uint32_t pc) { return g_ovl->runtime_call_should_return(pc); }
static inline void runtime_call_cancel_return(uint32_t pc) { g_ovl->runtime_call_cancel_return(pc); }

// Guaranteed tail transfers (see runtime_arm.h). Overlays are only ever built
// natively (gcc as C++, tcc as C), so the shim carries the native expansion
// alone: byte-for-byte the historical `call; return` text, through the thunks
// above, with no new callback and no ABI change.
#define GBARECOMP_TAIL_CALL(fn) fn(); return
#define GBARECOMP_TAIL_DISPATCH(pc) runtime_dispatch(pc); return
#define GBARECOMP_TAIL_DISPATCH_WITH_EXCHANGE(pc) runtime_dispatch_with_exchange(pc); return

// ── Timing / scheduling ──
static inline void runtime_tick(uint32_t c) { g_ovl->runtime_tick(c); }
static inline int  runtime_should_yield(void) { return g_ovl->runtime_should_yield(); }
static inline void runtime_idle_backedge(uint32_t pc) { g_ovl->runtime_idle_backedge(pc); }
static inline uint32_t runtime_mem_cycles(uint32_t a, uint32_t w, uint32_t s) { return g_ovl->runtime_mem_cycles(a, w, s); }
static inline uint32_t runtime_mul_cycles(uint32_t rs, uint32_t sv, uint32_t ex) { return g_ovl->runtime_mul_cycles(rs, sv, ex); }
static inline uint32_t runtime_exception_return_refill(uint32_t pc) { return g_ovl->runtime_exception_return_refill(pc); }
static inline uint32_t runtime_prefetch_stall_delta(uint32_t w, uint32_t pc, uint32_t t) { return g_ovl->runtime_prefetch_stall_delta(w, pc, t); }
// runtime_wait_inline.h — opcode-fetch / prefetch timing helpers inlined
// into generated code. Included by runtime_arm.h (static build) and by the
// Stage-2 overlay shim; each includer first makes `g_runtime_waits` (the
// active bus's `RuntimeWaitTable`) and `runtime_prefetch_stall_delta`
// visible, so the generated bodies stay byte-identical across both builds.
//
// The table belongs to the active bus (gba::GbaBus::wait_table) and follows
// WAITCNT and the EWRAM control register. Codegen constant-folds the fetch
// waits of fixed-bus code regions and reads this table only for EWRAM and
// cartridge code; these helpers cover what is only known at run time. The
// arithmetic is runtime_wait_model.h, the same code the bus model runs.




#ifndef UINT32_MAX
typedef unsigned char uint8_t; typedef signed char int8_t;
typedef unsigned short uint16_t; typedef signed short int16_t;
typedef unsigned int uint32_t; typedef signed int int32_t;
typedef unsigned long long uint64_t; typedef signed long long int64_t;
#define UINT32_MAX 0xffffffffu
#endif


// runtime_wait_model.h — pure opcode-fetch / GamePak-prefetch timing over a
// RuntimeWaitTable (runtime_arm_types.h). No globals: shared verbatim by the
// bus model (src/gba/gba_waitstates.cpp, i.e. the interpreter's
// Bus::code_wait / prefetch_stall) and the helpers inlined into generated
// code (runtime_wait_inline.h), so both execution paths run one
// implementation.




#ifndef UINT32_MAX
typedef unsigned char uint8_t; typedef signed char int8_t;
typedef unsigned short uint16_t; typedef signed short int16_t;
typedef unsigned int uint32_t; typedef signed int int32_t;
typedef unsigned long long uint64_t; typedef signed long long int64_t;
#define UINT32_MAX 0xffffffffu
#endif




// Wait states (beyond the base cycle) of one opcode fetch at `pc`: 16-bit for
// THUMB, 32-bit for ARM, sequential or not. Regions above 0Fh never hold
// code and cost nothing extra.
static inline uint32_t rwt_code_wait(const RuntimeWaitTable* t, uint32_t pc,
                                     uint32_t thumb, uint32_t sequential) {
    const uint32_t region = pc >> 24;
    if (region > 0xFu) return 0u;
    if (thumb) return sequential ? t->s16[region] : t->n16[region];
    return sequential ? t->s32[region] : t->n32[region];
}

// GamePak prefetch buffer: the adjusted stall of a `wait`-cycle data access
// or multiply by the instruction at `insn_pc` (exactly mGBA 1d201b22
// src/gba/memory.c GBAMemoryStall). Identity unless the code runs from the
// cartridge ROM (regions 08h-0Dh) with WAITCNT bit 14 set; callers only ask
// for data accesses outside the cartridge space. Updates
// t->last_prefetched_pc. The result may be negative: opcodes the buffer
// fetched during the stall make the following fetches free.
static inline int32_t rwt_prefetch_stall(RuntimeWaitTable* t, int32_t wait,
                                         uint32_t insn_pc, uint32_t thumb) {
    const uint32_t region = insn_pc >> 24;
    if (region < 0x8u || region > 0xDu || !t->prefetch)
        return wait;  // the wait is the stall

    // mGBA reads gprs[ARM_PC], which runs two instructions ahead.
    const uint32_t pc = insn_pc + (thumb ? 4u : 8u);

    // Don't prefetch too much if this overlaps a previous prefetch.
    int32_t previous_loads = 0;
    int32_t max_loads = 8;
    const uint32_t dist = t->last_prefetched_pc - pc;
    if (dist < 16u) {
        previous_loads = (int32_t)(dist >> 1);
        max_loads -= previous_loads;
    }

    // Sequential halfword fetches the buffer completes during the stall.
    const int32_t s = t->s16[region];
    int32_t stall = s + 1;
    int32_t loads = 1;
    while (stall < wait && loads < max_loads) {
        stall += s;
        ++loads;
    }
    t->last_prefetched_pc = pc + 2u * (uint32_t)(loads + previous_loads - 1);

    // The wait cannot take less time than the prefetch stalls.
    if (stall > wait) wait = stall;
    // The next opcode fetch was charged as N; it becomes an S.
    wait -= (int32_t)t->n16[region] - s;
    // The next `loads` S fetches are already done.
    wait -= stall;
    return wait;
}


// Pipeline refill after a PC write: the N+S opcode fetch pair in the target
// region and instruction set (mGBA ARMWritePC/ThumbWritePC wait part; the
// two base cycles are already in the instruction's fixed cost).
static inline uint32_t runtime_refill_cycles(uint32_t target_pc,
                                             uint32_t thumb) {
    return rwt_code_wait(&g_runtime_waits, target_pc, thumb, 0u) +
           rwt_code_wait(&g_runtime_waits, target_pc, thumb, 1u);
}

// GamePak prefetch-buffer adjustment of a `wait`-cycle stall by the
// cartridge instruction at `pc` (emitted only for cartridge code). Data
// accesses to the cartridge space itself stop the prefetcher, so they are
// never adjusted; a multiply passes addr 0. Returns the (wrapping) delta to
// add. The buffer model itself stays out of line (one call only while the
// buffer is enabled) to keep generated code small.
static inline uint32_t runtime_prefetch_adjust(uint32_t wait, uint32_t addr,
                                               uint32_t pc, uint32_t thumb) {
    if (!g_runtime_waits.prefetch || addr >= 0x08000000u) return 0u;
    return runtime_prefetch_stall_delta(wait, pc, thumb);
}


// ── Exceptions / PSR / mode ──
static inline void runtime_swi(uint32_t imm) { g_ovl->runtime_swi(imm); }
static inline void runtime_irq(uint32_t ret) { g_ovl->runtime_irq(ret); }
#define GBARECOMP_TAIL_SWI(imm) runtime_swi(imm); return
static inline uint32_t runtime_mrs_cpsr(void) { return g_ovl->runtime_mrs_cpsr(); }
static inline uint32_t runtime_mrs_spsr(void) { return g_ovl->runtime_mrs_spsr(); }
static inline void runtime_msr_cpsr(uint32_t v, uint32_t m) { g_ovl->runtime_msr_cpsr(v, m); }
static inline void runtime_msr_spsr(uint32_t v, uint32_t m) { g_ovl->runtime_msr_spsr(v, m); }
static inline uint32_t runtime_read_user_reg(uint32_t r) { return g_ovl->runtime_read_user_reg(r); }
static inline void runtime_write_user_reg(uint32_t r, uint32_t v) { g_ovl->runtime_write_user_reg(r, v); }
static inline void runtime_exception_return(uint32_t pc) { g_ovl->runtime_exception_return(pc); }
static inline void runtime_restore_cpsr_from_spsr(void) { g_ovl->runtime_restore_cpsr_from_spsr(); }

// ── Instrumentation ──
static inline void runtime_insn_fp(void) { g_ovl->runtime_insn_fp(); }
static inline int runtime_trace_enabled(void) { return g_runtime_trace_enabled != 0u; }
static inline void runtime_trace_event(uint32_t k, uint32_t pc, uint32_t a, uint32_t v, uint32_t aux) { g_ovl->runtime_trace_event(k, pc, a, v, aux); }
static inline void runtime_unimplemented_op(const char* op, uint32_t pc) { g_ovl->runtime_unimplemented_op(op, pc); }

)BOFC";
