> [!NOTE]
> **AI usage disclosure:** This project is being developed with AI assistance.

# Breath of Fire Recomp (BOF1R) — v1

A native Windows recompilation of the Game Boy Advance version of
Breath of Fire. It uses the clean USA ROM with the Breath of Fire
Improved 2.2 patch applied.

Windows only. Bring your own clean USA ROM — no game ROM is included.
An open-source BIOS is included; see `data/NOTICES.txt` in the
download for its notice and the other bundled notices.

## Quick start

1. Download the v1 ZIP and extract the whole thing to a writable
   folder. Keep `BOF1R.exe`, `SDL2.dll`, `libtcc.dll`, and the
   `data/` folder together.
2. Run `BOF1R.exe` and pick your clean USA Breath of Fire GBA ROM
   (`.gba`) when asked.
3. First launch checks your ROM, applies the Improved 2.2 patch,
   and builds the game on your PC. That took about 16 seconds on
   the test PC; later launches reuse the built game and took about
   4 seconds. Your times may vary.

The launcher stays on screen showing "Launching..." until the
game window opens. Your ROM is only read, not changed. Saves and
the built game are kept next to `BOF1R.exe`, so keep that folder
when you move it.

## Menu and controls

Open the Recomp Menu with **F1** or the controller's left trigger.
It pauses the game and has:

- **Widescreen** — on/off
- **Fullscreen** — on/off
- **Resolution / scaling** — window size, Auto or 1×–10×
- **Filter** — Off, Scanlines, or Bilinear (scanlines need at
  least 2× scaling)
- **VSync** — On/Off (default On)
- **Fast Forward** — Off → 2× → 4×
- **Controls** — remap keyboard and controller buttons (up to two
  bindings per action), or reset to the default layout. The left
  stick also moves your character.
- **Quit Game** — asks Yes/No before quitting

Save with the game's own Save at shrines and other save points.
Continuing no longer uses up that save; saving again replaces it.

## Known issue

Widescreen edge rendering can show wrong or stale tiles in the
margins at some map edges. The original centre of the screen is
not affected. Turning widescreen off avoids it.

## Credits

- Breath of Fire Improved 2.2 by ThegreatBen, with text cleanup by
  FlamePurge, colour restoration by Asaki, and music restoration by
  Bregalad.
- Built with GBARecomp and SDL2. Bundled open-source BIOS and other
  notices are in `data/NOTICES.txt`.

## Building from source

See `docs/building.md` (placeholder — build steps to be filled in
for v1).

This is an unofficial fan project. Breath of Fire and its original
assets belong to their respective rights holders.
