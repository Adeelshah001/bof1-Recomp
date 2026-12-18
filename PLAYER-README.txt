Breath of Fire Recomp (BOF1R) - v1
Windows, USA ROM + Improved 2.2

This is an unofficial fan project, developed with AI assistance.
Breath of Fire and its original assets belong to their respective
rights holders.

QUICK START
1. Extract the whole ZIP to a writable folder. Keep BOF1R.exe,
   SDL2.dll, libtcc.dll, and the data folder together.
2. Run BOF1R.exe and pick your clean USA Breath of Fire GBA ROM
   (.gba) when asked. No game ROM is included - bring your own.
3. First launch checks your ROM, applies the Breath of Fire
   Improved 2.2 patch, and builds the game on your PC. That took
   about 16 seconds on the test PC. Later launches reuse the built
   game and took about 4 seconds. Your times may vary.

The launcher stays on screen showing "Launching..." until the
game window opens. Your ROM is only read, not changed. Saves and
the built game are kept next to BOF1R.exe, so keep that folder
when you move it.
An open-source BIOS is included (not a Nintendo BIOS); see
data/NOTICES.txt for its notice and the other bundled notices.

MENU AND CONTROLS
Open the Recomp Menu with F1 or the controller's left trigger.
It pauses the game and has:

- Widescreen: on/off
- Fullscreen: on/off
- Resolution / scaling: window size, Auto or 1x-10x
- Filter: Off, Scanlines, or Bilinear (scanlines need at least
  2x scaling)
- VSync: On/Off (default On)
- Fast Forward: Off -> 2x -> 4x
- Controls: remap keyboard and controller buttons (up to two
  bindings per action), or reset to the default layout. The left
  stick also moves your character.
- Quit Game: asks Yes/No before quitting

Save with the game's own Save at shrines and other save points.
Continuing no longer uses up that save; saving again replaces it.

KNOWN ISSUE
Widescreen edge rendering can show wrong or stale tiles in the
margins at some map edges. The original centre of the screen is
not affected. Turning widescreen off avoids it.

CREDITS
Breath of Fire Improved 2.2 by ThegreatBen, with text cleanup by
FlamePurge, colour restoration by Asaki, and music restoration by
Bregalad. Built with GBARecomp and SDL2.
