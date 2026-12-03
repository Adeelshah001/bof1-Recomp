#include <cstdint>
#include <cstdlib>
#include <filesystem>
#include <iostream>
#include <unistd.h>
#ifdef __APPLE__
#include <mach-o/dyld.h>
#include <string>
#endif
#include <vector>

int main(int argc, char** argv) {
    unsetenv("BASH_ENV");
    std::error_code error;
#ifdef __APPLE__
    uint32_t size = 0;
    _NSGetExecutablePath(nullptr, &size);
    std::string path(size, '\0');
    if (_NSGetExecutablePath(path.data(), &size) != 0) return 1;
    auto executable = std::filesystem::canonical(path.c_str(), error);
#else
    auto executable = std::filesystem::read_symlink("/proc/self/exe", error);
#endif
    if (!error) {
        setenv("BOF1R_OMNI_LAUNCHER", executable.c_str(), 1);
        const auto setup =
            (executable.parent_path() / "scripts/setup-linux.sh").string();
        // execvp does the same PATH search for "bash" as execlp while
        // letting the caller's arguments through untouched.
        char bash[] = "bash";  // writable: vector<char*> elements are char*
        std::vector<char*> args{bash, const_cast<char*>(setup.c_str())};
        args.insert(args.end(), argv + 1, argv + argc);
        args.push_back(nullptr);
        execvp("bash", args.data());
    }
    std::cerr << "Could not start Breath of Fire Recomp setup.\n";
    return 1;
}
