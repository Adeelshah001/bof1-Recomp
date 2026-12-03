# macOS port feasibility (#6)

**Apple Silicon compile/link checked; real macOS gameplay not tested.**
The [first macOS GitHub Actions run](https://github.com/Adeelshah001/bof1-Recomp/actions/runs/47050568492)
passed using synthetic inputs only. It ran on the isolated
[`dot/macos-build-check` branch](https://github.com/Adeelshah001/bof1-Recomp/tree/dot/macos-build-check).
No game files, distribution artifacts, or release were involved.
 This is a host and packaging
port, not a new game decompilation. The ROM translation and SDL game code
stay the same. Start with a native Apple Silicon developer build; validate
Intel separately before promising two packages or a universal build.

## What already works in the design

- The project's CMake target links SDL2 outside Windows and compiles the
  translated game as C++20. The pinned
  [GBARecomp](https://github.com/mstan/gbarecomp/tree/c1a5fda36fb41c2fcba6c901692006ac69d50555)
  has macOS overlay cache identifiers and Apple-specific linker handling.
  Those are useful starting points, not proof that BOF1R builds on macOS.
- GitHub documents native Apple Silicon `macos-15` and Intel
  `macos-15-intel` runners in its
  [runner reference](https://docs.github.com/en/actions/reference/runners/github-hosted-runners).
  Use one job per target, not Rosetta as evidence of Intel/ARM parity.
- SDL2 supports native macOS distribution as an
  [application bundle](https://wiki.libsdl.org/SDL2/README-macos).

## First implementation slice

1. Fix executable discovery on Apple using `_NSGetExecutablePath` and
   canonicalization. Keep existing Win32 and Linux paths. Test absolute,
   relative, PATH, symlink, spaces and non-ASCII paths.
2. Use native Apple Clang, CMake/Ninja and SDL2 for a local developer build
   from the same validated player-owned game inputs. Check `file` and
   `otool -L`; ensure no build-machine or package-manager absolute library
   path survives into an artifact. First CI can compile with non-game
   fixtures. Do not put a ROM, patch archive, retail BIOS, or save on public
   runners.
3. Run the actual game on an M-series Mac, including ROM-folder/picker flow
   once the native launcher exists, title, gameplay, sound, controller,
   save/reload and Recomp Menu. Keep generated files and saves in a writable
   path; a signed application bundle cannot safely rewrite itself.
4. Add a macOS first-run launcher with a native picker/progress display.
   Do not reuse Linux setup unchanged: it depends on `/proc/self/exe`,
   `flock`, `nproc`, a newer Bash, GNU copy flags, and Zenity. Avoid the
   Linux fully static launcher flags.
5. Add arch-specific Mach-O ZIPs and validators only after CI and a hardware
   smoke test pass. The current updater's non-Windows asset path selects
   Linux and depends on Zenity. Bypass it on Mac until architecture-specific
   assets, a native prompt and the safe update path are verified.

## Risks and acceptance

- Verify runtime self-healing with Apple Clang and macOS dynamic libraries.
  Test a cold and warm cache and validate an interpreter fallback before
  relying on dynamic overlays.
- Treat Developer ID signing, notarization and hardened-runtime loading as
  release work, not as prerequisites for the local developer spike. See
  [Apple's notarization guidance](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution).
  Never add a broad hardened-runtime exception without measuring why it is
  needed.
- A cross-compile is not gameplay verification. The active Dot cloud and
  connected laptop do not provide a Mac. A native runner can unblock build
  checks; a Mac is still needed for first-run UI, audio, controller and visual
  proof.
