#include "update_check.h"
#include <cassert>
#include <cerrno>
#include <string_view>

static int helper_removal_attempts = 0;
// Interpose the POSIX C API on the disposable native Linux test only.
// Intentionally never remove the fixture, even on the buggy baseline.
extern "C" int remove(const char* filename) noexcept {
    if (std::string_view(filename).ends_with("/BOF1R-update.exe")) ++helper_removal_attempts;
    errno = EACCES;
    return -1;
}

int main(int argc, char** argv) {
    assert(argc == 2);
    using namespace bof1r::update;
    auto work = fs::path(argv[1]);
    for (auto mode : {"preview", "private", "unstamped", "malformed"}) {
        const auto install = work / mode;
        fs::create_directories(install / "preparation");
        fs::create_directories(install / "LocalBuild/update");
        if (std::string(mode) != "unstamped") {
            const auto version = std::string(mode) == "preview" ? "v0.0-omni-preview" :
                                 std::string(mode) == "malformed" ? "v0.4." : "v0.4.4";
            std::ofstream(install / "VERSION") << version;
        }
        if (std::string(mode) == "private")
            std::ofstream(install / "preparation/private-rom-only") << "yes";
        const auto helper = install / "LocalBuild/update/BOF1R-update.exe";
        std::ofstream(helper) << "retain this fixture";
        const auto before = helper_removal_attempts;
        if (std::string_view(mode) == "malformed" && VersionNumber("v0.4.") != -1)
            return 40;
        if (RunStartupCheck(install, install / "BOF1R.exe") || helper_removal_attempts != before ||
                ReadTextFile(helper) != "retain this fixture") {
            std::fprintf(stderr, "%s: guarded startup touched the previous updater helper\n", mode);
            return 41;
        }
    }
    assert(VersionNumber("v0.4.4") > VersionNumber("v04"));
    assert(VersionNumber("v0.4") == VersionNumber("v04"));
    return 0;
}
