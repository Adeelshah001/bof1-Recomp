# BOF1R Launcher

`BOF1R-Launcher.exe` (project root) is the everyday entry point. Source:
`launcher/launcher.cpp` (single file, Win32 GUI, no console windows).
The build script compiles it with cl.exe when the source is newer than
the exe; a launcher compile failure only warns - it never fails the
game build. If the exe is locked (the launcher started the build), the
new launcher lands as `BOF1R-Launcher.new.exe` and is swapped in when
the launcher window closes.

## Behaviour

- **First run / missing files:** if any of the build inputs are absent
  from the root (`Breath of Fire (USA).zip`, the Improved 7z,
  `gba_bios.bin`, `gbarecomp-cli-windows-x86_64.zip`) or `BOF1R.exe`
  has never been built, the launcher asks for each missing file with a
  file picker, copies it in, and runs a full build with a progress bar.
- **Update check:** on start (and on demand) it runs `git fetch` and
  compares HEAD with `origin/main`. If an update exists it says how
  many files changed and waits for the user to press Update.
- **Update:** `git pull --ff-only`, then the changed files pick the
  build scope:
  - only `src/` changed -> **fast build** (`start_bof1r_recomp.ps1
    -FastBuild`: VS tools + cmake build only, seconds)
  - only docs/assets changed -> no build at all
  - `game.toml`, `patches/`, `CMakeLists.txt`, the build script or
    `launcher/` changed -> full build script
- **Progress:** the build script prints `##PHASE <pct> <label>` markers
  (a `lo-hi` range is interpolated from ninja's `[n/m]` step lines);
  the launcher turns them into the progress bar. All child processes
  run hidden (`CREATE_NO_WINDOW`).
- **Play:** starts `BOF1R.exe` and closes the launcher.

State: `launcher.ini` in the root records the last built commit.
Kill switch for battle widescreen etc. is unrelated to the launcher.
