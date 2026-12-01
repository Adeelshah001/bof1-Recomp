# Breath of Fire Recomp first-time setup

On Windows x64, run `./start_bof1r_recomp.ps1 -BuildBootstrap` from the
project root. This uses Visual Studio x64 C++ Build Tools to create
`BOF1R.exe` from the root `BOF1R.cpp` without game inputs. It exits if
`BOF1R.exe` already exists, including when the game is already installed.

Open `BOF1R.exe`. Setup detects existing inputs in the project root and
offers file pickers for the missing ones. Imported files are copied locally
without replacing existing files. The ROM can be either the original USA
ZIP or the extracted `Breath of Fire (USA).gba`. The other inputs are the
Improved 7z archive and `gba_bios.bin`. A developer checkout also needs the
GBARecomp Windows CLI ZIP, which the player package includes. The game icon
is optional. Keep private inputs out of Git.

Select **Build game**. The same PowerShell script verifies the assets and
uses the existing CMake build directory. The centered progress layout follows
DWG2Recomp's `launcher/SetupProgress.cs` at `1c4d0a1` with a warm Breath of
Fire palette. If a build fails, inspect `LocalBuild/setup.log`, fix the
reported issue, and retry. To correct an input that already exists, move it
out of the project folder or replace it with the correct file before retrying.

Once the build succeeds, **Install & play** closes setup and starts the game.
Closing the completed dialog installs it for the next launch. A helper under
`LocalBuild/bootstrap-staging` waits for the setup process to exit before
moving the staged game over root `BOF1R.exe`. PowerShell's standard build and
`-FastBuild` still write the game directly to the project root.

The earlier `launcher/launcher.cpp` is retained for reference. The current
build script produces the single root entry point. Repository updates use
the usual Git workflow outside setup.

## Player ZIPs

`scripts/package-release.py` assembles the Windows x64 and Linux x86-64
ZIPs from the project source and pinned preparation inputs. Run it for each
platform with `--output` and `--cache` outside the checkout. Windows bundles
the compiler and build tools. Linux uses installed build tools and SDL2 and
offers Zenity UI when available. Both packages open via `BOF1R.exe`, which
setup replaces with the game once compilation succeeds.

Run `scripts/check-release.py` on both ZIPs before distribution. A new
version tag runs the release workflow, which assembles, checks and uploads
both player ZIPs and their SHA-256 file. The published archive contains no
private game inputs or generated game executable.
