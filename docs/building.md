# Breath of Fire Recomp — v1 source

Windows-only, USA ROM only. The player supplies their own clean USA
Breath of Fire (GBA) ROM; first launch applies the Improved 2.2 IPS
from `data\`, discovers the game functions and compiles them locally
with the bundled TinyCC (fast first run, cached after that). No ROM,
BIOS dump, executable or save is in this tree.

v1 keeps the v0.4.8 feature set (widescreen, fullscreen,
resolution Auto/1-10x, filter Off/Scanlines/Bilinear, VSync
On/Off (default On), fast forward Off/2x/4x,
keyboard+controller remap with reset defaults, quit
confirmation, persistent in-game save) minus the
Language row and the update checker, which are removed: no
`update.cpp`, no `update_check.h`, no WinHTTP, no `--language` /
`--check-update` options. The launcher stays visible showing
"Launching..." until the game window appears, and shows no
known-issues line. Known issue: widescreen edge rendering can
show imperfect margin tiles in some scenes.

## Layout

- `slim\` — C++ launcher (`main/io/platform/cart/local-native`),
  builds `BOF1R.exe`. `slim\CMakeLists.txt` is the build entry point
  and refuses non-Windows targets.
- `src\` — game runner (`main.cpp`, linked in as `entry_usa`) plus
  field/battle/menu view headers, native mixer, SHA-256.
- `engine\` — GBARecomp engine source (menu in
  `engine\src\runtime\bof1r_recomp_menu.h`).
- `dependencies\` — miniz, toml++, patched TinyCC source tarball,
  and `open-bios-generated\` (generated source for the open GBA BIOS
  replacement; existing project material, kept as-is).
- `tools\glue\` — local native-compile glue (`discovery.cpp`,
  `shim.h`, digest anchor). `slim\make-native-glue.py` regenerates
  it from `engine\`.

Provenance: assembled from the Dec 10 RC3 corresponding-source
archive (v0.4.8 base + slim patch + renderer patch + game overlay,
already applied there) with `battle_*`/`menu_view`/`title_boot`
headers from the Dec 5 repo `src\`. The Dec 11 `field_view.h`
variant was not used: it drops the authored-margin edge provider
(`field_map_edges.h`) that RC3 ships, so RC3's matched pair stays.

## Build (author machine, Windows)

Toolchain: LLVM-MinGW 23.1.7, CMake + Ninja, SDL2 2.32.10 SDK.
Build `libtcc.dll` from `dependencies\BOF1R-Windows-TinyCC-stackfix-rc2-source.tar.gz`
first, then configure `slim\` with:

- `GBARECOMP_ROOT=<tree>\engine`
- `MINIZ_SOURCE=<tree>\dependencies\miniz`
- `LOCAL_GLUE=<tree>\tools\glue`
- `TINYCC_INCLUDE=<extracted tinycc dir>` and `TINYCC_LINK=<libtcc.dll>`
- `GBARECOMP_TOMLPP_INCLUDE_DIR=<tree>\dependencies\tomlplusplus`
- `GBARECOMP_GENERATED_BIOS_DIR=<tree>\dependencies\open-bios-generated`
- `GBARECOMP_STATIC_RELEASE=OFF`
- `SDL2_INCLUDE_DIR` / `SDL2_LIBRARY` from the SDL2 SDK
- `LOCAL_DIGEST_MAKER` only for the internal digest-generation build

Build Release. The bare player package is `BOF1R.exe`, `SDL2.dll`,
`libtcc.dll`, `data\` (`usa.ips`, `usa.toml`, `native-digests.bin`,
`open-gba-bios.bin`, `base.ini`, `NOTICES.txt`), `README.txt`,
`VERSION` (`v1`), `SHA256SUMS.txt`. The `data\` files are package
inputs, not part of this source tree; keep the Improved IPS and open
BIOS notices in `data\NOTICES.txt`.
