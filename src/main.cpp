#include <cstdlib>
#include <filesystem>
#include <string>
#include <vector>

#include "field_view.h"
#include "runtime.h"
#include "title_boot.h"

namespace {

void SetDefaultEnv(const char* key, const std::string& value) {
#ifdef _WIN32
    if (!std::getenv(key)) _putenv_s(key, value.c_str());
#else
    setenv(key, value.c_str(), 0);
#endif
}

}

int main(int argc, char** argv) {
    const auto exe_path = std::filesystem::absolute(argv[0]);
    std::string executable = exe_path.string();
    const auto install = exe_path.parent_path();
    const auto logs = install / "logs";
    std::filesystem::create_directories(logs);
    std::filesystem::current_path(logs);
    SetDefaultEnv("GBARECOMP_HEAL_CACHE", (install / "cache").string());
    SetDefaultEnv("GBARECOMP_HEAL_BACKEND", "gcc");
#ifdef _WIN32
    SetDefaultEnv("GBARECOMP_HEAL_CXX",
                  (install / "overlay_toolchain" / "mingw64" / "bin" / "g++.exe").string());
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

    std::string config = (install / "game.toml").string();
    char config_option[] = "--config";
    std::vector<char*> args{executable.data(), config_option, config.data()};
    args.insert(args.end(), argv + 1, argv + argc);
    char rom_hash_option[] = "--rom-sha1";
    args.insert(args.end(), {rom_hash_option, rom_sha1});

    return gbarecomp::run_game(static_cast<int>(args.size()), args.data(), options);
}
