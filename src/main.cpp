#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cwchar>
#include <filesystem>
#include <fstream>
#include <thread>
#include <cerrno>
#include <string>
#include <vector>

#ifdef _WIN32
#include <windows.h>
#include <shellapi.h>
#elif defined(__APPLE__)
#include <mach-o/dyld.h>
#include <limits.h>
#else
#include <limits.h>
#include <unistd.h>
#endif
#ifndef _WIN32
#include <spawn.h>
#include <sys/wait.h>
extern char** environ;
#endif

#include "field_view.h"
#include "native_mixer.h"
#include "runtime.h"
#include "title_boot.h"
#include "update_check.h"

namespace {

void SetDefaultEnv(const char* key, const std::string& value) {
#ifdef _WIN32
    if (!std::getenv(key)) _putenv_s(key, value.c_str());
#else
    setenv(key, value.c_str(), 0);
#endif
}

// Full path of the running executable, from the OS rather than
// argv[0]: a shortcut, a PATH launch or a relative invocation used
// to resolve the install dir against the caller's working directory.
std::filesystem::path exe_path(const char* argv0) {
#ifdef _WIN32
    wchar_t buf[MAX_PATH];
    const DWORD n = GetModuleFileNameW(nullptr, buf, MAX_PATH);
    if (n > 0 && n < MAX_PATH) return std::filesystem::path(buf);
#elif defined(__APPLE__)
    char buf[PATH_MAX];
    uint32_t size = sizeof(buf);
    if (_NSGetExecutablePath(buf, &size) == 0)
        return std::filesystem::weakly_canonical(buf);
#else
    char buf[PATH_MAX];
    const ssize_t n = readlink("/proc/self/exe", buf, sizeof(buf) - 1);
    if (n > 0) {
        buf[n] = '\0';
        return std::filesystem::path(buf);
    }
#endif
    return std::filesystem::absolute(argv0);
}

#ifdef _WIN32
// UTF-16 -> UTF-8 (the reverse of update_check.h's Widen).
std::string Narrow(const wchar_t* text) {
    if (!text || !*text) return {};
    int size = WideCharToMultiByte(CP_UTF8, 0, text, -1, nullptr, 0, nullptr, nullptr);
    if (size <= 1) return {};
    std::string out(static_cast<std::size_t>(size - 1), '\0');
    WideCharToMultiByte(CP_UTF8, 0, text, -1, out.data(), size, nullptr, nullptr);
    return out;
}
#endif

// fs::path::string() on Windows encodes with the ANSI code page and
// throws on characters outside it; go through the wide form instead
// so non-ASCII install paths survive as UTF-8.
std::string PathString(const std::filesystem::path& path) {
#ifdef _WIN32
    return Narrow(path.c_str());
#else
    return path.string();
#endif
}

int RequestedLocale() {
    const char* locale = std::getenv("BOF1R_OMNI_LANGUAGE");
    if (!locale) return 0;
    constexpr const char* ids[] = {"", "en", "fr", "de", "ja"};
    for (int i = 1; i <= 4; ++i)
        if (std::strcmp(locale, ids[i]) == 0) return i;
    return 0;
}

std::filesystem::path EnvPath(const char* key
#ifdef _WIN32
                              , const wchar_t* wide_key
#endif
) {
#ifdef _WIN32
    const auto* value = _wgetenv(wide_key);
    if (value) return std::filesystem::path(value);
#endif
    const auto* value_utf8 = std::getenv(key);
    if (!value_utf8) return {};
    return std::filesystem::path(reinterpret_cast<const char8_t*>(value_utf8));
}

#ifdef _WIN32
struct WindowsHealPaths {
    std::filesystem::path compiler;
    std::filesystem::path engine;
};

WindowsHealPaths ResolveWindowsHealPaths(const std::filesystem::path& app,
                                         const std::filesystem::path& root) {
    namespace fs = std::filesystem;
    const auto engine_at = [](const fs::path& package) -> fs::path {
        const auto engine = package / "preparation" / "gbarecomp";
        for (const auto* header : {"src/runtime/overlay_runtime_arm.h", "src/runtime/overlay_abi.h",
                                   "src/armv4t/runtime_arm_types.h", "src/armv4t/runtime_wait_inline.h"}) {
            std::error_code ec;
            if (!fs::is_regular_file(engine / header, ec)) return {};
        }
        return engine;
    };
    const auto active_engine = app.empty() ? fs::path{} : engine_at(app);
    for (const auto& package : {app, root}) {
        if (package.empty()) continue;
        const auto engine = active_engine.empty() ? engine_at(package) : active_engine;
        const auto mingw = package / "preparation" / "mingw64";
        const auto compiler = mingw / "bin" / "g++.exe";
        std::error_code ec;
        if (!engine.empty() && fs::is_regular_file(compiler, ec) &&
            fs::is_regular_file(mingw / "lib/gcc/x86_64-w64-mingw32/16.2.0/specs", ec))
            return {compiler, engine};
        const auto legacy = package / "overlay_toolchain" / "mingw64" / "bin" / "g++.exe";
        if (fs::is_regular_file(legacy, ec)) return {legacy, engine};
    }
    return {root / "overlay_toolchain" / "mingw64" / "bin" / "g++.exe", active_engine};
}
#endif

std::filesystem::path OmniLauncher() {
    auto path = EnvPath("BOF1R_OMNI_LAUNCHER"
#ifdef _WIN32
                        , L"BOF1R_OMNI_LAUNCHER"
#endif
    );
    std::error_code ec;
    if (!path.is_absolute() || !std::filesystem::is_regular_file(path, ec)) return {};
    return path;
}

std::string VersionCaption(const std::filesystem::path& install) {
    const auto package = EnvPath("BOF1R_OMNI_APP"
#ifdef _WIN32
                                 , L"BOF1R_OMNI_APP"
#endif
    );
    const auto root = EnvPath("BOF1R_OMNI_ROOT"
#ifdef _WIN32
                              , L"BOF1R_OMNI_ROOT"
#endif
    );
    const auto version_root = !package.empty() ? package : !root.empty() ? root : install;
    std::ifstream input(version_root / "VERSION");
    if (input.peek() == 'v') input.get();
    std::string caption = "v";
    for (int c; caption.size() < 17 && (c = input.get()) != EOF;) {
        if ((c < '0' || c > '9') && c != '.') break;
        caption += static_cast<char>(c);
    }
    while (caption.size() > 1 && caption.back() == '.') caption.pop_back();
    return caption.size() > 1 ? caption : "";
}

void CheckForUpdate(const void* context) {
    const auto& launcher = *static_cast<const std::filesystem::path*>(context);
#ifdef _WIN32
    auto command = L"\"" + launcher.native() + L"\" --check-update";
    STARTUPINFOW startup{sizeof(startup)};
    PROCESS_INFORMATION child{};
    const auto cwd = launcher.parent_path();
    if (CreateProcessW(launcher.c_str(), command.data(), nullptr, nullptr, FALSE,
                       0, nullptr, cwd.c_str(), &startup, &child)) {
        CloseHandle(child.hThread);
        CloseHandle(child.hProcess);
        return;
    }
#else
    auto file = launcher.native();
    char option[] = "--check-update";
    char* args[] = {file.data(), option, nullptr};
    pid_t child;
    if (posix_spawn(&child, launcher.c_str(), nullptr, nullptr, args, environ) == 0) {
        std::thread([child] {
            while (waitpid(child, nullptr, 0) == -1 && errno == EINTR) {}
        }).detach();
        return;
    }
#endif
    std::fprintf(stderr, "Could not start the Omni update check.\n");
}

// The new process must compute its own default cache and log locations.
// Leave explicit overrides alone.
void ClearIfDefault(const char* variable, const std::filesystem::path& description) {
    const char* value = std::getenv(variable);
    if (!value || PathString(description) != value) return;
#ifdef _WIN32
    _putenv_s(variable, "");
    SetEnvironmentVariableA(variable, nullptr);
#else
    unsetenv(variable);
#endif
}

int RestartWithLanguage(const std::filesystem::path& launcher, int language) {
    if (language < 1 || language > 4) return 1;
    const char* active_region = std::getenv("BOF1R_OMNI_REGION");
    const bool keep_eu = language == 1 && active_region && std::strcmp(active_region, "eu") == 0;
#ifdef _WIN32
    const wchar_t* locales[] = {L"", L"en", L"fr", L"de", L"ja"};
    auto command = L"\"" + launcher.native() + L"\" --language " + locales[language];
    if (keep_eu) command += L" --region eu";
    STARTUPINFOW startup{sizeof(startup)};
    PROCESS_INFORMATION child{};
    const auto cwd = launcher.parent_path();
    if (CreateProcessW(launcher.c_str(), command.data(), nullptr, nullptr, FALSE,
                       0, nullptr, cwd.c_str(), &startup, &child)) {
        CloseHandle(child.hThread);
        CloseHandle(child.hProcess);
        return 0;
    }
    MessageBoxW(nullptr, L"Could not restart the Omni launcher. Open BOF1R again.",
                L"Breath of Fire Recomp", MB_OK | MB_ICONERROR);
#else
    // execv() replaces this process image instead of spawning a child:
    // BOF1R-game is the Terminal PTY session leader on macOS, and
    // exiting a session leader delivers SIGHUP to the foreground
    // process group, killing a freshly posix_spawn()ed launcher.
    // The launcher re-execs the game, so the session never ends.
    constexpr const char* ids[] = {"", "en", "fr", "de", "ja"};
    auto file = launcher.native();
    std::string option = "--language", region_option = "--region", eu = "eu", id = ids[language];
    char* args[] = {file.data(), option.data(), id.data(),
                    keep_eu ? region_option.data() : nullptr, eu.data(), nullptr};
    std::fflush(nullptr);  // execv() never returns: flush C streams first
    execv(launcher.c_str(), args);
    std::fprintf(stderr, "Could not restart the Omni launcher. Open BOF1R again.\n");
#endif
    return 1;
}

}  // namespace

int main(int argc, char** argv) {
#ifdef _WIN32
    // argv is ANSI-encoded, which mangles non-ASCII install paths in
    // the --apply-update arguments; rebuild UTF-8 args from the wide
    // command line and use them for everything below.
    std::vector<std::string> utf8_args;
    std::vector<char*> wide_argv;
    {
        int wargc = 0;
        LPWSTR* wargv = CommandLineToArgvW(GetCommandLineW(), &wargc);
        if (wargv) {
            // --apply-update takes two install paths: dispatch from
            // the wide argv so they reach ApplyUpdate as native wide
            // paths. Narrowing to UTF-8 first and letting fs::path
            // decode it as ANSI would double-mangle non-ASCII names.
            if (wargc >= 5 && std::wcscmp(wargv[1], L"--apply-update") == 0) {
                const int rc = bof1r::update::ApplyUpdate(
                    std::filesystem::path(wargv[2]), std::filesystem::path(wargv[3]),
                    std::wcstoll(wargv[4], nullptr, 10));
                LocalFree(wargv);
                return rc;
            }
            for (int i = 0; i < wargc; ++i) utf8_args.push_back(Narrow(wargv[i]));
            LocalFree(wargv);
            for (auto& arg : utf8_args) wide_argv.push_back(arg.data());
            wide_argv.push_back(nullptr);  // argv is null-terminated by contract
            argc = static_cast<int>(utf8_args.size());
            argv = wide_argv.data();
        }
    }
#endif
    // Self-update helper mode: a copy of this executable, launched by
    // the update check after the player agreed to install. It waits
    // for the game (argv[4] = its pid) to exit, swaps the package
    // files, and relaunches. See update_check.h.
    if (argc >= 5 && std::strcmp(argv[1], "--apply-update") == 0) {
        return bof1r::update::ApplyUpdate(argv[2], argv[3], std::atoll(argv[4]));
    }
    const auto exe_file = exe_path(argv[0]);
    std::string executable = PathString(exe_file);
    const auto install = exe_file.parent_path();
    const auto logs = install / "logs";
    // A read-only install dir must not abort startup: log creation is
    // best-effort, and the process working directory is never moved
    // (user-supplied relative path flags resolve against the caller's
    // own directory, as they expect).
    std::error_code ec;
    std::filesystem::create_directories(logs, ec);
    SetDefaultEnv("GBARECOMP_HEAL_CACHE", PathString(install / "cache"));
#if !defined(__APPLE__)
    SetDefaultEnv("GBARECOMP_HEAL_BACKEND", "gcc");
#endif
    // The runtime's self-heal coverage / miss-proposal logs honour
    // these env paths; left unset they land in the caller's working
    // directory. Default them into logs/ (same filenames the runtime
    // itself picks for this game's code); a caller's own setting
    // still wins. The code is the profile's game code (ABFE USA,
    // ABFP Europe, ABFJ Japan).
#if defined(BOF1R_REGIONAL_PROFILE) && BOF1R_REGIONAL_PROFILE == 1
    const char* const game_code = "ABFP";
#elif defined(BOF1R_REGIONAL_PROFILE) && BOF1R_REGIONAL_PROFILE == 2
    const char* const game_code = "ABFJ";
#else
    const char* const game_code = "ABFE";
#endif
    SetDefaultEnv("GBARECOMP_COVERAGE_JSON",
                  PathString(logs / ("recomp_coverage_" +
                                     std::string(game_code) + ".json")));
    SetDefaultEnv("GBARECOMP_MISS_FRAG",
                  PathString(logs / ("recomp_master_misses_" +
                                     std::string(game_code) + ".toml.frag")));
#ifdef _WIN32
    const auto omni_root = EnvPath("BOF1R_OMNI_ROOT", L"BOF1R_OMNI_ROOT");
    const auto app = EnvPath("BOF1R_OMNI_APP", L"BOF1R_OMNI_APP");
    const auto tools = ResolveWindowsHealPaths(app, omni_root.empty() ? install : omni_root);
    const bool set_heal_compiler = !std::getenv("GBARECOMP_HEAL_CXX");
    const bool set_heal_headers = !tools.engine.empty() && !std::getenv("GBARECOMP_HEAL_INCLUDE_ROOT");
    SetDefaultEnv("GBARECOMP_HEAL_CXX", PathString(tools.compiler));
    if (set_heal_headers) SetDefaultEnv("GBARECOMP_HEAL_INCLUDE_ROOT", PathString(tools.engine));
#else
    // The compiler setup-linux.sh checks for and the framework's
    // default on this platform.
    SetDefaultEnv("GBARECOMP_HEAL_CXX", "c++");
#endif

    gbarecomp::RunOptions options;
#ifdef BOF1R_REGIONAL_PROFILE
    options.builtin_game_name = BOF1R_REGIONAL_PROFILE == 1
        ? "Breath of Fire (Europe) - Improved Preview"
        : "Breath of Fire (Japan) - Improved Preview";
#else
    options.builtin_game_name = "Breath of Fire Improved";
#endif
    const auto launcher = OmniLauncher();
    const auto version_caption = VersionCaption(install);
    options.bof1r_version = version_caption.c_str();
    if (!launcher.empty()) {
        options.bof1r_check_update = CheckForUpdate;
        options.bof1r_update_context = &launcher;
    }
    int next_language = 0;
    options.bof1r_language = RequestedLocale();
    options.requested_bof1r_language = launcher.empty() ? nullptr : &next_language;
    options.freely_resizable_window = true;
    options.diagnostic_replay_default = false;
    options.assist_fast_forward_multiplier_default = 4;
#if !defined(BOF1R_REGIONAL_PROFILE)
    char rom_sha1[] = "9344dcd2c815e6a5f54ead51dc45d734c3141506";
    options.builtin_rom_sha1 = rom_sha1;
    options.max_view_width = 288;
    options.max_resize_view_width = 288;
    options.resize_driven_view = true;
    options.enable_widescreen_toggle = true;
    options.startup_ready = bof1r::title_ready;
    options.extended_view_init = bof1r::install_battle_view;
    options.extended_view_frame = bof1r::update_field_view;
#endif

    const auto versioned_config = EnvPath("BOF1R_OMNI_GAME_CONFIG"
#ifdef _WIN32
                                          , L"BOF1R_OMNI_GAME_CONFIG"
#endif
    );
    std::string config = PathString(versioned_config.is_absolute() ?
                                    versioned_config : install / "game.toml");
    char config_option[] = "--config";
    std::vector<char*> args{executable.data(), config_option, config.data()};
    args.insert(args.end(), argv + 1, argv + argc);
#if !defined(BOF1R_REGIONAL_PROFILE)
    bool caller_set_sha1 = false;
    for (int i = 1; i < argc; ++i) {
        if (std::strcmp(argv[i], "--rom-sha1") == 0 ||
            std::strncmp(argv[i], "--rom-sha1=", 11) == 0) {
            caller_set_sha1 = true;
        }
    }
    char rom_hash_option[] = "--rom-sha1";
    if (!caller_set_sha1) {
        args.insert(args.end(), {rom_hash_option, rom_sha1});
    }

#endif

    // Player installs check for the next release before starting
    // (plain launches only — tooling/rig runs pass arguments and are
    // never interrupted). Fail-soft: any problem and the game starts.
    if (argc == 1 && !std::getenv("BOF1R_OMNI_ROOT") &&
        bof1r::update::RunStartupCheck(install, exe_file)) return 0;

    // BOF-specific native mixer (src/native_mixer.h): arms the RAM
    // dispatch hook that replaces the guest's 0x030054B0 mix loop for
    // the upcoming run; the runtime clears it when the run returns.
    // Kill switch: GBARECOMP_BOF1R_NATIVE_MIXER=0.
#if !defined(BOF1R_REGIONAL_PROFILE)
    bof1r::mixer::install();
#endif

    const int result = gbarecomp::run_game(static_cast<int>(args.size()), args.data(), options);
    if (result != 0 || !next_language) return result;
    ClearIfDefault("GBARECOMP_HEAL_CACHE", install / "cache");
    ClearIfDefault("GBARECOMP_COVERAGE_JSON",
                   logs / ("recomp_coverage_" + std::string(game_code) + ".json"));
    ClearIfDefault("GBARECOMP_MISS_FRAG",
                   logs / ("recomp_master_misses_" + std::string(game_code) + ".toml.frag"));
#ifdef _WIN32
    if (set_heal_compiler) ClearIfDefault("GBARECOMP_HEAL_CXX", tools.compiler);
    if (set_heal_headers) ClearIfDefault("GBARECOMP_HEAL_INCLUDE_ROOT", tools.engine);
#endif
    return RestartWithLanguage(launcher, next_language);
}
