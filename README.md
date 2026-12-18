> [!NOTE]
> **AI usage disclosure:** This project is being developed with AI assistance.

<p align="center">
  <img src="breath_of_fire_recomp_logo.png" alt="Breath of Fire Recomp" width="700">
</p>
<p align="center">A native Windows recompilation of the Game Boy Advance version of Breath of Fire.</p>
<p align="center"><a href="https://github.com/Adeelshah001/bof1-Recomp/releases/latest"><strong>Download the latest release</strong></a></p>
<p align="center"><a href="https://ko-fi.com/adeelshah"><img src="Ko-fi%20banner.png" alt="Support me on Ko-fi" width="300"></a></p>

## v1

- **One version:** USA ROM + ThegreatBen's Breath of Fire Improved 2.2 patch, Windows x64 only.
- **Bring your own ROM:** a clean USA Breath of Fire GBA ROM. No ROM is included. The Improved 2.2 patch is applied for you on first launch, and the game is compiled on your PC.
- **Launcher:** pick your ROM, watch the first-launch build progress, then Launch. The launcher stays on screen showing "Launching..." until the game window opens.
- **Recomp Menu:** Open with **F1** or the left trigger. Pause, adjust settings, or quit with confirmation.
- **Display:** Widescreen, fullscreen, Auto or 1×–10× window scaling, Off/Scanlines/Bilinear filters, and VSync (default On). Scanlines need at least 2× output.
- **Controls:** Remap the keyboard or controller, use two bindings per action, and optionally share a button between actions. Controls labels follow the active device.
- **Fast Forward:** Cycle Off → 2× → 4× without muting the game.
- **Persistent in-game Save:** Save where the original game allows it. Continuing no longer consumes that save.
- Includes the MIT-licensed Cult-of-GBA open BIOS. No Nintendo BIOS, no game ROM.

### Known issue

- **Edge rendering:** the widescreen margins can show wrong or stale tiles at some map edges. This is known and being worked on; the original 240-pixel centre is unaffected. Turning widescreen off avoids it.

## Requirements and quick start

1. Download the Windows ZIP and extract the whole ZIP to a writable folder. Keep `BOF1R.exe`, `SDL2.dll`, `libtcc.dll`, and the `data/` folder together.
2. Run `BOF1R.exe` and pick your clean USA Breath of Fire GBA ROM (`.gba`) when asked.
3. First launch checks your ROM, applies the Improved 2.2 patch, and builds the game on your PC — about 16 seconds on the test PC; later launches reuse the built game and took about 4 seconds. Your times may vary.

Your ROM is only read, not changed. Saves and the built game are kept next to `BOF1R.exe`, so keep that folder when you move it.

## Credits

- Breath of Fire Improved 2.2 by ThegreatBen, with text cleanup by FlamePurge, colour restoration by Asaki, and music restoration by Bregalad.
- Built with [GBARecomp](https://github.com/mstan/gbarecomp) and SDL2. Bundled open-source BIOS and other notices are in `data/NOTICES.txt` in the download.

## Source and contributions

See [docs/building.md](docs/building.md) for developer setup, or [open an issue](https://github.com/Adeelshah001/bof1-Recomp/issues) with feedback. Do not upload game files or saves to the repository.

This is an unofficial fan project. Breath of Fire and its original assets belong to their respective rights holders.
