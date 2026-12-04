#include <cstdlib>
#include <filesystem>
#include <iostream>
#include <string>
#include <utility>
#include <windows.h>

#include "overlay_compile.h"
#include "windows-heal-paths.inc"

namespace fs = std::filesystem;

void require(bool ok, const std::string& failure) {
    if (!ok) {
        std::cerr << failure << '\n';
        std::exit(1);
    }
}

// An authored tiny routine, not a ROM or a game-code fragment. ARM MOV R0,#42; BX LR.
void check_overlay(const fs::path& cache, bool cold) {
    constexpr uint32_t base = 0x08000000u;
    constexpr uint8_t code[] = {0x2a,0x00,0xa0,0xe3,0x1e,0xff,0x2f,0xe1};
    gbarecomp::OverlayWorkItem work{base, false, code, sizeof code, base, {}};
    GbaOverlayCallbacks callbacks{};
    ArmCpuState cpu{};
    cpu.R[14] = base + 8;
    RuntimeWaitTable waits{};
    unsigned trace = 0;
    unsigned long long cycles = 0;
    uint32_t no_pc = 0;
    void (*entry)(uint32_t) = nullptr;
    callbacks.abi_version = GBA_OVERLAY_ABI_VERSION;
    callbacks.cpu = &cpu;
    callbacks.runtime_insn_trace = &trace;
    callbacks.runtime_trace_enabled = &trace;
    callbacks.runtime_cycles = &cycles;
    callbacks.runtime_break_pc = &no_pc;
    callbacks.runtime_resume_pc = &no_pc;
    callbacks.runtime_native_ram_base = &no_pc;
    callbacks.runtime_fn_entry_hook = &entry;
    callbacks.gba_mod_function_entry = [](uint32_t, int, ArmCpuState*) { return 0; };
    callbacks.runtime_should_yield = [] { return 0; };
    callbacks.runtime_waits = &waits;
    callbacks.runtime_tick = [](uint32_t) {};
    callbacks.runtime_call_should_return = [](uint32_t) { return 1; };
    callbacks.runtime_dispatch = [](uint32_t) {};
    callbacks.runtime_dispatch_with_exchange = [](uint32_t) {};
    callbacks.runtime_prefetch_stall_delta = [](uint32_t, uint32_t, uint32_t) { return 0u; };
    gbarecomp::OverlayCompiled opened;
    std::string err;
    if (!gbarecomp::overlay_compile_one(work, cache.string(), &callbacks, cold,
                                        gbarecomp::HealBackend::Gcc, &opened, &err))
        require(false, (cold ? "Cold compile failed: " : "Warm load failed: ") + err);
    require(opened.module && opened.fn, "Overlay did not yield a native function");
    opened.fn();
    require(cpu.R[0] == 42, "Native ARM fixture returned the wrong result");
}

int wmain(int argc, wchar_t** argv) {
    require(argc == 7, "Expected app, root, compiler, engine, mode and cache");
    const auto paths = ResolveWindowsHealPaths(fs::path(argv[1]), fs::path(argv[2]));
    require(paths.compiler == fs::path(argv[3]), "Wrong Windows runtime compiler selected");
    require(paths.engine == fs::path(argv[4]), "Wrong Windows overlay header tree selected");
    const std::wstring mode = argv[5];
    if (mode != L"resolve") {
        for (const auto& [key, value] : {
                std::pair{"GBARECOMP_HEAL_CXX", paths.compiler},
                std::pair{"GBARECOMP_HEAL_INCLUDE_ROOT", paths.engine}}) {
            if (mode == L"legacy-cold" && std::string(key) == "GBARECOMP_HEAL_INCLUDE_ROOT") continue;
            const auto* override = std::getenv(key);
            const auto expected = override ? std::string(override) : PathString(value);
            SetDefaultEnv(key, PathString(value));
            require(std::getenv(key) && expected == std::getenv(key), "Runtime path override lost");
        }
        check_overlay(fs::path(argv[6]), mode != L"warm");
    }
    return 0;
}
