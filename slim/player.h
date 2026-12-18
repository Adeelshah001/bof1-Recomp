#pragma once
#include <cstdint>
#include <filesystem>
#include <functional>
#include <map>
#include <optional>
#include <set>
#include <span>
#include <stdexcept>
#include <string>
#include <vector>
namespace slim {
namespace fs = std::filesystem;
using Bytes = std::vector<uint8_t>;
using View = std::span<const uint8_t>;
using Files = std::map<std::string, Bytes>;
constexpr size_t MiB = 1024 * 1024;
struct Rom {
  std::string region;
  Bytes bytes;
};
[[noreturn]] inline void fail(const std::string &message) {
  throw std::runtime_error(message);
}
std::string utf(const fs::path &);
std::string digest(View);
Bytes read(const fs::path &, size_t);
std::string line(const fs::path &);
void write(const fs::path &, View, bool replace = false);
void writet(const fs::path &, const std::string &, bool replace = false);
void dir(const fs::path &);
bool regular(const fs::path &);
Rom identify(const fs::path &);
Files prepare(const Rom &, const fs::path &data);
std::set<std::string> required();
bool allowed(std::string_view);
void validate(const fs::path &, bool binary = true);
std::map<std::string, std::string> sums(View, bool outer = false);
std::string bin();
fs::path exe();
fs::path pick();
void info(const std::string &, bool error = false);
// Styled launcher window (platform.cpp). check returns "" for a verified
// ROM, else the error to show. launch prepares/compiles, reporting
// (percent, status); it throws std::exception on failure and the window
// stays open showing the message. run then plays the game on the
// launcher thread and returns its exit code; the launcher stays visible
// showing "Launching..." until another visible top-level window of this
// process (the game window) appears, then hides. If run throws or
// returns before that window appears, the launcher is restored with the
// error so the player can retry or quit. Returns the game's exit code,
// or nothing if the player quit before launching.
struct LauncherHooks {
  std::function<std::string(const fs::path &)> check;
  std::function<void(const fs::path &,
                     const std::function<void(int, const std::string &)> &)>
      launch;
  std::function<int()> run;
};
std::optional<int> launcher(const fs::path &initial_rom,
                            const LauncherHooks &hooks);
void env(const char *, const std::string &);
bool version(const std::string &);
fs::path install_root(const fs::path &);
fs::path active(const fs::path &);
} // namespace slim
