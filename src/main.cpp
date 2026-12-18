#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <string>
#include <vector>

#include <windows.h>

#include "field_view.h"
#include "native_mixer.h"
#include "runtime.h"
#include "title_boot.h"

namespace {

void SetDefaultEnv(const char* key, const std::string& value) {
    if (!std::getenv(key)) _putenv_s(key, value.c_str());
}

// UTF-16 -> UTF-8.
std::string Narrow(const wchar_t* text) {
    if (!text || !*text) return {};
    int size = WideCharToMultiByte(CP_UTF8, 0, text, -1, nullptr, 0, nullptr, nullptr);
    if (size <= 1) return {};
    std::string out(static_cast<std::size_t>(size - 1), '\0');
    WideCharToMultiByte(CP_UTF8, 0, text, -1, out.data(), size, nullptr, nullptr);
    return out;
}

// fs::path::string() on Windows encodes with the ANSI code page and
// throws on characters outside it; go through the wide form instead
// so non-ASCII install paths survive as UTF-8.
std::string PathString(const std::filesystem::path& path) {
    return Narrow(path.c_str());
}

std::filesystem::path EnvPath(const char* key, const wchar_t* wide_key) {
    const auto* value = _wgetenv(wide_key);
    if (value) return std::filesystem::path(value);
    const auto* value_utf8 = std::getenv(key);
    if (!value_utf8) return {};
    return std::filesystem::path(reinterpret_cast<const char8_t*>(value_utf8));
}

std::string VersionCaption(const std::filesystem::path& install) {
    const auto package = EnvPath("BOF1R_OMNI_APP", L"BOF1R_OMNI_APP");
    const auto root = EnvPath("BOF1R_OMNI_ROOT", L"BOF1R_OMNI_ROOT");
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

}  // namespace

// Game-runner entry, linked into the slim launcher as entry_usa
// (BOF1R_SLIM_ENTRY=bof_run_usa; see slim/CMakeLists.txt).
int BOF1R_SLIM_ENTRY(int argc, char** argv) {
    // The verified player passes a virtual per-profile executable for engine settings.
    const auto exe_file = std::filesystem::u8path(argv[0]);
    std::string executable = PathString(exe_file);
    const auto install = exe_file.parent_path();
    const auto logs = install / "logs";
    // A read-only install dir must not abort startup: log creation is
    // best-effort, and the process working directory is never moved
    // (user-supplied relative path flags resolve against the caller's
    // own directory, as they expect).
    std::error_code ec;
    std::filesystem::create_directories(logs, ec);
    _putenv_s("GBARECOMP_SELFHEAL_RECOMPILE", "0");
    // The runtime's self-heal coverage / miss-proposal logs honour
    // these env paths; left unset they land in the caller's working
    // directory. Default them into logs/ (same filenames the runtime
    // itself picks for this game's code, ABFE USA); a caller's own
    // setting still wins.
    SetDefaultEnv("GBARECOMP_COVERAGE_JSON",
                  PathString(logs / "recomp_coverage_ABFE.json"));
    SetDefaultEnv("GBARECOMP_MISS_FRAG",
                  PathString(logs / "recomp_master_misses_ABFE.toml.frag"));

    gbarecomp::RunOptions options;
    options.builtin_game_name = "Breath of Fire Improved";
    const auto version_caption = VersionCaption(install);
    options.bof1r_version = version_caption.c_str();
    options.freely_resizable_window = true;
    options.diagnostic_replay_default = false;
    options.assist_fast_forward_multiplier_default = 4;
    char rom_sha1[] = "9344dcd2c815e6a5f54ead51dc45d734c3141506";
    options.builtin_rom_sha1 = rom_sha1;
    options.max_view_width = 288;
    options.max_resize_view_width = 288;
    options.resize_driven_view = true;
    options.enable_widescreen_toggle = true;
    options.startup_ready = bof1r::title_ready;
    options.extended_view_init = bof1r::install_battle_view;
    options.extended_view_frame = bof1r::update_field_view;

    const auto versioned_config = EnvPath("BOF1R_OMNI_GAME_CONFIG",
                                          L"BOF1R_OMNI_GAME_CONFIG");
    std::string config = PathString(versioned_config.is_absolute() ?
                                    versioned_config : install / "game.toml");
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

    // BOF-specific native mixer (src/native_mixer.h): arms the RAM
    // dispatch hook that replaces the guest's 0x030054B0 mix loop for
    // the upcoming run; the runtime clears it when the run returns.
    // Kill switch: GBARECOMP_BOF1R_NATIVE_MIXER=0.
    bof1r::mixer::install();

    return gbarecomp::run_game(static_cast<int>(args.size()), args.data(), options);
}
