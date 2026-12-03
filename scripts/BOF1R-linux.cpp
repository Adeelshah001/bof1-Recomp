#include <cstdlib>
#include <filesystem>
#include <iostream>
#include <unistd.h>
#include <vector>

int main(int argc, char** argv) {
    unsetenv("BASH_ENV");
    std::error_code error;
    auto executable = std::filesystem::read_symlink("/proc/self/exe", error);
    if (!error && chdir(executable.parent_path().c_str()) == 0) {
        const auto game = executable.parent_path() / "BOF1R-game";
        if (std::filesystem::is_regular_file(executable.parent_path() / "preparation/private-rom-only", error) &&
            std::filesystem::is_regular_file(game, error)) {
            execv(game.c_str(), argv);
            std::cerr << "Could not start the installed game.\n";
            return 1;
        }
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
