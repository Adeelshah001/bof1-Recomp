> [!NOTE]
> **AI usage disclosure:** This project is being developed with AI assistance.

<p align="center">
  <img src="breath_of_fire_recomp_logo.png" alt="Breath of Fire Recomp" width="700">
</p>
<p align="center"><strong>English</strong> · <a href="README.fr.md">Français</a> · <a href="README.de.md">Deutsch</a> · <a href="README.ja.md">日本語</a></p>
<p align="center">A native Windows, Linux, and macOS recompilation of the Game Boy Advance version of Breath of Fire.</p>
<p align="center"><a href="https://github.com/Adeelshah001/bof1-Recomp/releases/latest"><strong>Download the latest release</strong></a></p>
<p align="center"><a href="https://adeelshah001.github.io/bof1-Recomp/dashboard/"><strong>Live development dashboard</strong></a></p>
<p align="center"><a href="https://ko-fi.com/adeelshah"><img src="Ko-fi%20banner.png" alt="Support me on Ko-fi" width="300"></a></p>

## Features

- **Omni launcher:** Start from a supported clean USA, European, or Japanese GBA ROM. The launcher prepares and builds the game on first use.
- **Recomp Menu:** Open with **F1** or the left trigger. Pause, adjust settings, check for updates, or quit with confirmation.
- **Display:** USA widescreen, fullscreen, Auto or 1×–10× window scaling, and optional scanlines or bilinear filtering. Scanlines need at least 2× output.
- **Controls:** Remap the keyboard or controller, use two bindings per action, and optionally share a button between actions. Controls labels follow the active device.
- **Fast Forward:** Cycle Off → 2× → 4× without muting the game.
- **Persistent in-game Save:** Save where the original game allows it. Continuing no longer consumes that save.
- **Breath of Fire Improved 2.2:** Includes ThegreatBen’s USA patch. Europe and Japan get verified parts of the patch and are still regional previews.

## Game languages

- **USA ROM:** English.
- **European ROM:** English, French, and German, with a shared save.
- **Japanese ROM:** Japanese.

Save before changing language: the game restarts. Switching regions requires the corresponding ROM and uses a separate save.

## Requirements and quick start

1. Download the ZIP for Windows x64, Linux x86-64, or macOS (Apple Silicon or Intel).
2. Extract the whole ZIP to a writable folder. Put your clean ROM in `game/` or select it on launch.
3. Run `BOF1R.exe` on Windows or Linux, or `BOF1R.command` on macOS. The first launch builds the game.

See the [player setup guide](docs/player-setup.txt) for platform dependencies and update instructions. If fresh Windows setup reports missing Git, install Git for Windows and make it available on PATH. The package includes an open-source BIOS; it does not include a Nintendo BIOS or any game ROM.

## Source and contributions

This project uses [GBARecomp](https://github.com/mstan/gbarecomp) and SDL2. See [the Windows build script](start_bof1r_recomp.ps1) for developer setup, or [open an issue](https://github.com/Adeelshah001/bof1-Recomp/issues) with feedback. Do not upload game files or saves to the repository.

This is an unofficial fan project. Breath of Fire and its original assets belong to their respective rights holders.
