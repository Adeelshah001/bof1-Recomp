#include "player.h"
#ifndef BOF1R_FIXTURE_GAME
#include "local-native.h"
#endif
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <fstream>
#include <iostream>
#include <optional>
#include <sstream>
#define NOMINMAX
#include <windows.h>

// Depends on the Win32 types above.
#include <shellapi.h>
#ifdef BOF1R_FIXTURE_GAME
// A deliberate nonzero sentinel: synthetic QA must never mistake this for a
// real boot.
static int run_cart(std::string_view, int, char **,
                    const std::vector<uint8_t> &) {
  return 93;
}
#else
int run_cart(std::string_view, int, char **, const std::vector<uint8_t> &);
#endif
using namespace slim;
namespace {
std::string generic(const fs::path &p) {
  auto s = p.generic_u8string();
  std::string out(s.begin(), s.end());
  if (out.find_first_of("\"\r\n") != out.npos)
    fail("Unsupported character in game path");
  return out;
}
std::string path_key(std::string &text, const std::string &section,
                     const std::string *change = nullptr) {
  std::istringstream lines(text);
  std::ostringstream output;
  std::string line, current, found;
  unsigned count = 0;
  while (std::getline(lines, line)) {
    if (line.ends_with('\r'))
      line.pop_back();
    if (line.starts_with("[") && line.ends_with("]"))
      current = line;
    if (current == "[" + section + "]" && line.starts_with("path = ")) {
      auto val = line.substr(7);
      if (val.size() < 2 || val.front() != '"' || val.back() != '"')
        fail("Unsupported " + section + " path");
      found = val.substr(1, val.size() - 2);
      if (change)
        line = "path = \"" + *change + "\"";
      ++count;
    }
    output << line << '\n';
  }
  if (count != 1 || found.empty())
    fail("Cannot preserve " + section + " path");
  if (change)
    text = output.str();
  return found;
}
std::string as_text(const fs::path &p) {
  auto b = read(p, 2 * MiB);
  return {b.begin(), b.end()};
}
struct Choice {
  fs::path source;
  Rom rom;
};
Choice verified(const fs::path &p) {
  auto r = identify(p);
  if (r.region != "usa")
    fail("This build supports clean USA ROMs only.");
  return Choice{fs::absolute(p), std::move(r)};
}
// A ROM already configured (saved path or game folder), without asking.
// The launcher shows this so a cached setup launches in one click.
std::optional<Choice> find_choice(const fs::path &root,
                                  const fs::path &specified) {
  auto state = root / ".bof1r-slim", profiles = root / "LocalBuild/profiles";
  if (!specified.empty())
    return verified(specified);
  std::vector<fs::path> sources, games;
  auto recall = [&](const fs::path &p) {
    if (regular(p))
      sources.push_back(fs::u8path(line(p)));
  };
  recall(state / "usa.rom");
  recall(profiles / "usa" / "source-rom.txt");
  for (auto &e : fs::directory_iterator(root / "game")) {
    if (!regular(e.path()))
      continue;
    auto x = utf(e.path().extension());
    std::transform(x.begin(), x.end(), x.begin(),
                   [](unsigned char c) { return char(std::tolower(c)); });
    if (x == ".gba" || x == ".zip")
      games.push_back(e.path());
    if (games.size() > 128)
      break;
  }
  std::sort(games.begin(), games.end());
  sources.insert(sources.end(), games.begin(), games.end());
  std::set<fs::path> seen;
  for (auto &p : sources)
    if (fs::is_regular_file(p) && seen.insert(p).second)
      try {
        return verified(p);
      } catch (const std::runtime_error &) { /* Not a verified USA ROM. */ }
  return {};
}
std::optional<Choice> choose(const fs::path &root, const fs::path &specified) {
  if (auto found = find_choice(root, specified))
    return found;
  auto p = pick();
  if (p.empty())
    return {};
  return verified(p);
}
using Progress = std::function<void(int, const std::string &)>;
struct Prepared {
  std::string region;
  std::vector<std::string> pass;
  Bytes rom_bytes;
  bool only = false, blocked = false;
};
// Patch, configure and (first launch) compile. Progress feeds the
// launcher window; command-line launches pass a no-op.
Prepared prepare_all(const fs::path &root, const fs::path &app, Choice c,
                     const std::vector<std::string> &game, bool only,
                     const Progress &progress) {
  auto begin = std::chrono::steady_clock::now();
  auto state = root / ".bof1r-slim";
  auto region = c.rom.region;
  auto profile = root / "LocalBuild/profiles" / region;
  dir(root / "LocalBuild");
  dir(root / "LocalBuild/profiles");
  dir(profile);
  auto data = profile / "slim-data";
  dir(data);
  // This directory holds only ROM-derived bytes.
  const auto manifest = sums(read(app / "SHA256SUMS.txt", 65536));
  data /= manifest.at("data/usa.ips");
  dir(data);
  progress(15, "Applying the Improved patch\u2026");
  auto derived = prepare(c.rom, app / "data");
  for (auto &[n, b] : derived)
    write(data / n, b);
  auto cfg = as_text(app / "data" / (region + ".toml"));
  auto rompath = generic(data / fs::u8path(path_key(cfg, "rom")).filename());
  auto biospath = generic(app / "data/open-gba-bios.bin");
  path_key(cfg, "rom", &rompath);
  path_key(cfg, "bios", &biospath);
  auto s = path_key(cfg, "save");
  if (regular(profile / "game.toml")) {
    auto old = as_text(profile / "game.toml");
    s = path_key(old, "save");
  }
  auto save = fs::weakly_canonical(profile / fs::u8path(s));
  auto path = generic(save);
  path_key(cfg, "save", &path);
  fs::create_directories(save.parent_path());
  auto live =
      profile /
      ("slim-" +
       digest({reinterpret_cast<const uint8_t *>(cfg.data()), cfg.size()})
           .substr(0, 24) +
       ".toml");
  writet(live, cfg);
  if (!fs::exists(fs::symlink_status(profile / "config.ini")))
    write(profile / "config.ini", read(app / "data/base.ini", MiB));
  writet(state / (region + ".rom"), generic(c.source) + "\n", true);
  writet(state / "last-region", region + "\n", true);
  env("GBARECOMP_STRICT_STATIC", "0");
  env("GBARECOMP_SELFHEAL_RECOMPILE", "0");
  env("BOF1R_OMNI_ROOT", utf(root));
  env("BOF1R_OMNI_APP", utf(app));
  env("BOF1R_OMNI_REGION", region);
  env("BOF1R_OMNI_LAUNCHER", utf(root / bin()));
  env("BOF1R_OMNI_GAME_CONFIG", utf(live));
  std::cerr << "Prepared " << region << " in "
            << std::chrono::duration_cast<std::chrono::milliseconds>(
                   std::chrono::steady_clock::now() - begin)
                   .count()
            << " ms\n";
  Prepared out{region, {utf(profile / "BOF1R-game")},
               derived.at(utf(fs::u8path(rompath).filename())), only, false};
  out.pass.insert(out.pass.end(), game.begin(), game.end());
  if (only)
    return out;
#ifndef BOF1R_FIXTURE_GAME
  progress(30, "Reading the game code\u2026");
  static const Progress *active = nullptr;
  active = &progress;
  set_native_progress([](int group_pct, bool compiling) {
    if (!active)
      return;
    const int pct = 30 + group_pct * 65 / 100;
    static int shown = -1;
    if (pct == shown)
      return;
    shown = pct;
    (*active)(pct, (compiling ? "Building the game for your PC\u2026 "
                               : "Loading\u2026 ") +
                       std::to_string(pct) +
                       (compiling
                            ? "% \u2014 first launch can take a few minutes."
                            : "%"));
  });
  bool ready = false;
  try {
    ready = prepare_usa_native(fs::u8path(rompath), live,
                               app / "data/native-digests.bin",
                               profile / "native-cache");
  } catch (...) {
    set_native_progress(nullptr);
    active = nullptr;
    throw;
  }
  set_native_progress(nullptr);
  active = nullptr;
  // Internal build target can generate verified hashes without gameplay.
  out.blocked = !ready;
#endif
  progress(100, "Starting game\u2026");
  return out;
}
int run_prepared(Prepared &p) {
  if (p.only || p.blocked)
    return 0;
  std::vector<char *> av;
  for (auto &s : p.pass)
    av.push_back(s.data());
  av.push_back(nullptr);
  return run_cart(p.region, int(p.pass.size()), av.data(), p.rom_bytes);
}
int start(std::vector<std::string> args) {
  auto self = exe(), app = self.parent_path(), root = install_root(app);
  if (args == std::vector<std::string>{"--self-check"}) {
    validate(app, true);
    return 0;
  }
  fs::path source;
  std::string wanted;
  std::vector<std::string> game;
  bool only = false;
  for (size_t i = 0; i < args.size(); i++) {
    auto opt = args[i];
    if (opt == "--prepare-only") {
      only = true;
      continue;
    }
    if (opt == "--window" || opt == "--no-window") {
      game.push_back(opt);
      continue;
    }
    if (i + 1 >= args.size())
      fail("Missing value: " + opt);
    auto v = args[++i];
    if (opt == "--region")
      wanted = v;
    else if (opt == "--rom")
      source = fs::u8path(v);
    else if (opt == "--frames" || opt == "--dump-png") {
      game.push_back(opt);
      game.push_back(v);
    } else
      fail("Unknown player option: " + opt);
  }
  if (!wanted.empty() && wanted != "usa")
    fail("This build supports clean USA ROMs only");
  wanted = "usa";
  validate(app, false);
  dir(root / ".bof1r-slim");
  dir(root / "game");
  if (args.empty()) {
    // Normal double-click launch: styled launcher window. A ROM that is
    // already configured is pre-filled, so Launch is one click and the
    // cached build is reused exactly as before.
    auto found = find_choice(root, {});
    std::optional<Prepared> prepared;
    LauncherHooks hooks;
    hooks.check = [](const fs::path &path) -> std::string {
      try {
        verified(path);
        return {};
      } catch (const std::exception &e) {
        return e.what();
      }
    };
    hooks.launch = [&](const fs::path &path, const Progress &progress) {
      progress(5, "Checking your ROM\u2026");
      prepared = prepare_all(root, app, verified(path), {}, false, progress);
    };
    // Runs inside the launcher, which stays visible with "Launching..."
    // until the game window appears (see player.h).
    hooks.run = [&] { return prepared ? run_prepared(*prepared) : 0; };
    auto result = launcher(found ? found->source : fs::path{}, hooks);
    return result ? *result : 0;
  }
  // Command-line launches (--rom, --prepare-only, QA flags) keep the
  // previous flow with no launcher window.
  auto c = choose(root, source);
  if (!c)
    return 0;
  auto prepared = prepare_all(root, app, std::move(*c), game, only,
                              [](int, const std::string &) {});
  return run_prepared(prepared);
}
} // namespace
int main(int argc, char **argv) {
  (void)argc; (void)argv;
  std::vector<std::string> args;
  int n = 0;
  auto w = CommandLineToArgvW(GetCommandLineW(), &n);
  if (!w)
    return 1;
  for (int i = 1; i < n; i++)
    args.push_back(utf(fs::path(w[i])));
  LocalFree(w);
  try {
    return start(args);
  } catch (const std::exception &e) {
    std::cerr << "BOF1R: " << e.what() << '\n';
    if (args.empty())
      try {
        info(e.what(), true);
      } catch (...) {
      }
    return 1;
  }
}
