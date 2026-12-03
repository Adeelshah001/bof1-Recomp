# BOF1R ROM-only launcher review

This branch adds an opt-in private test package to the existing launcher.
The ordinary public package still uses its existing setup. Do not merge or
publish private packages before native platform testing and patch distribution
permission have been confirmed.

## Play a private test package

1. Extract the full ZIP into a new writable, unsynced folder.
2. Put one clean USA Breath of Fire GBA ROM in the adjacent game/ folder, or
   select the .gba or original USA ZIP when asked.
3. Open BOF1R.exe (run ./BOF1R.exe on Linux). Setup verifies the original ROM,
   applies Improved 2.2 to a copy and compiles your game. On Windows select
   Install & play when prompted. A second launch reuses the compiled game.
   If setup fails, keep LocalBuild/setup.log.

The package supplies the exact Improved 2.2 patch by ThegreatBen and the
MIT-licensed Cult of GBA BIOS. It does not contain a ROM or the Nintendo BIOS.
Private packages do not auto-update. Linux requirements are documented in
docs/player-setup.txt in the repository.

## Build a private package from this branch

Use your own authorized copy of Breath of Fire Improved 2.2.ips, not the full
7z archive or a patched ROM. Packaging checks its SHA-1, then downloads and
checks the pinned MIT replacement BIOS and license. It never reads or bundles
a ROM or a Nintendo BIOS.

    python3 scripts/package-release.py linux --version v0.3.5 --output out --cache .cache --private-improved-ips "/path/to/Breath of Fire Improved 2.2.ips"

Replace linux with windows if the x86_64-w64-mingw32-g++ cross-compiler is
installed. The optional --cxx switch can point at an equivalent compiler.
Only the explicitly named private build includes the patch. No public CI or
release workflow passes the flag. Do not distribute the private ZIP.
