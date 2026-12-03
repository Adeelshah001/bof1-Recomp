#include <cstdlib>
#include <cstring>
#include <cwchar>
#include <filesystem>
#include <string>
#include <vector>

#ifdef _WIN32
#include <windows.h>
#include <shellapi.h>
#else
#include <limits.h>
#include <unistd.h>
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
    SetDefaultEnv("GBARECOMP_HEAL_BACKEND", "gcc");
    // The runtime's self-heal coverage / miss-proposal logs honour
    // these env paths; left unset they land in the caller's working
    // directory. Default them into logs/ (same filenames the runtime
    // itself picks for this game's code, ABFE); a caller's own
    // setting still wins.
    SetDefaultEnv("GBARECOMP_COVERAGE_JSON",
                  PathString(logs / "recomp_coverage_ABFE.json"));
    SetDefaultEnv("GBARECOMP_MISS_FRAG",
                  PathString(logs / "recomp_master_misses_ABFE.toml.frag"));
#ifdef _WIN32
    SetDefaultEnv("GBARECOMP_HEAL_CXX",
                  PathString(install / "overlay_toolchain" / "mingw64" / "bin" / "g++.exe"));
#else
    // The compiler setup-linux.sh checks for and the framework's
    // default on this platform.
    SetDefaultEnv("GBARECOMP_HEAL_CXX", "c++");
#endif

    char rom_sha1[] = "9344dcd2c815e6a5f54ead51dc45d734c3141506";
    gbarecomp::RunOptions options;
    options.builtin_game_name = "Breath of Fire Improved";
    options.builtin_rom_sha1 = rom_sha1;
    options.freely_resizable_window = true;
    options.diagnostic_replay_default = false;
    options.assist_fast_forward_multiplier_default = 4;
    options.max_view_width = 288;
    options.max_resize_view_width = 288;
    options.resize_driven_view = true;
    options.enable_widescreen_toggle = true;
    options.startup_ready = bof1r::title_ready;
    options.extended_view_init = bof1r::install_battle_view;
    options.extended_view_frame = bof1r::update_field_view;

    std::string config = PathString(install / "game.toml");
    char config_option[] = "--config";
    std::vector<char*> args{executable.data(), config_option, config.data()};
    args.insert(args.end(), argv + 1, argv + argc);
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

    // Player installs check for the next release before starting
    // (plain launches only — tooling/rig runs pass arguments and are
    // never interrupted). Fail-soft: any problem and the game starts.
    if (argc == 1 && bof1r::update::RunStartupCheck(install, exe_file)) return 0;

    // BOF-specific native mixer (src/native_mixer.h): arms the RAM
    // dispatch hook that replaces the guest's 0x030054B0 mix loop for
    // the upcoming run; the runtime clears it when the run returns.
    // Kill switch: GBARECOMP_BOF1R_NATIVE_MIXER=0.
    bof1r::mixer::install();

    return gbarecomp::run_game(static_cast<int>(args.size()), args.data(), options);
}
