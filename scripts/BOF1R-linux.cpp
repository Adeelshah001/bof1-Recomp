#include <filesystem>
#include <iostream>
#include <unistd.h>

int main() {
    std::error_code error;
    auto executable = std::filesystem::read_symlink("/proc/self/exe", error);
    if (!error && chdir(executable.parent_path().c_str()) == 0) {
        execl("/bin/bash", "bash", "scripts/setup-linux.sh", nullptr);
    }
    std::cerr << "Could not start Breath of Fire Recomp setup.\n";
    return 1;
}
