> [!NOTE]
> **AI usage disclosure:** This project is being developed with AI assistance.

<p align="center">
  <img src="breath_of_fire_recomp_logo.png" alt="Breath of Fire Recomp" width="700">
</p>
<p align="center">A Windows and Linux PC recompilation of Breath of Fire for the Game Boy Advance.</p>
<p align="center"><a href="https://github.com/Adeelshah001/bof1-Recomp/releases/latest"><strong>Download the latest release</strong></a></p>
<p align="center"><a href="https://adeelshah001.github.io/bof1-Recomp/dashboard/"><strong>Live development dashboard</strong></a> — milestones, builds and progress.</p>
<p align="center"><a href="https://ko-fi.com/adeelshah"><img src="Ko-fi%20banner.png" alt="Support me on Ko-fi" width="300"></a></p>

## Features

- **Widescreen:** Toggle between the original view and an extended view.
- **Resizable window:** Adjust the game window to your preference.
- **Fast forward:** Speed up gameplay by up to 4x using the default configuration.
- **Breath of Fire Improved:** Built around the USA GBA version with the Improved 2.2 patch by ThegreatBen.

Features are still being tested and may change.

## Requirements

- Windows x64, Linux x86-64, or macOS (Apple Silicon or Intel). See the [player setup instructions](docs/player-setup.txt) for toolchain requirements.
- Your own clean USA, European, or Japanese Breath of Fire GBA ROM. Omni handles regional preparation. The USA patch is included in v0.4.1 and newer.

No game ROM or Nintendo BIOS is included. The package supplies an open-source BIOS.

## Quick start

Choose the ZIP for your platform from [Releases](https://github.com/Adeelshah001/bof1-Recomp/releases) when available. Extract the whole ZIP and open `BOF1R.exe` (Windows/Linux) or `BOF1R.command` (macOS). Setup compiles the game from your local files and installs it at the same path. See the [player setup instructions](docs/player-setup.txt) for platform requirements.

## Building from source

The project uses [GBARecomp](https://github.com/mstan/gbarecomp) and SDL2.

The current development build requires Git, Visual Studio C++ Build Tools, CMake, Ninja, the GBARecomp CLI archive and the required game files. See [start_bof1r_recomp.ps1](start_bof1r_recomp.ps1) for the build process and exact input files.

## Contributing

Bug reports, suggestions and fixes are welcome through [GitHub Issues](https://github.com/Adeelshah001/bof1-Recomp/issues). Please keep game files out of the repository.

## Disclaimer

This is an unofficial fan project. Breath of Fire and its original assets belong to their respective rights holders.
