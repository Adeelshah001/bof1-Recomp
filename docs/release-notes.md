## Unreleased

Additional USA and JP coverage from PRs #65 and #64 is staged on main.

## Changes since v0.4.7

- **Windows updater hotfix:** Fixed a Windows PowerShell 5.1 launcher error that could start the previous game after a new update had already downloaded, verified, and built. The launcher now opens the verified game and keeps the existing save path. Retrying a completed update reuses its compiled files.
- No gameplay changes. The Linux and macOS builds are included for version consistency.

### If v0.4.7 still opens after updating on Windows

The old launcher cannot fix itself by retrying. If your **installed launcher is v0.4.7**, close the game and launcher, download and extract the v0.4.8 Windows ZIP, and keep the existing installation. In the folder beside your usual `BOF1R.exe`, rename the old `start_bof1r_recomp.ps1` to `start_bof1r_recomp.ps1.bak`, then copy in only the same-named script from the new ZIP. Reopen your usual `BOF1R.exe` and select your existing profile. Do not run the script directly or move your saves. Keep the original script as a backup. Do not use this file replacement on a different launcher version or a modified installation.

## Changes since v0.4.6

- Reworked the Recomp Menu: a larger centered panel, clearer text over in-game menus, scrolling, and **Quit Game** with confirmation.
- Added keyboard remapping, automatic switching based on which device you use, two bindings per action, and optional shared buttons. The Controls screen shows device-specific labels; the original game's prompts are unchanged.
- Added live fullscreen, Auto or 1×–10× window scaling, and Off, Scanlines or Bilinear display filters. Scanlines are visible at 2× or higher.
- Fast Forward now cycles **Off → 2× → 4×**. Existing game audio stays enabled. The selected speed resets to Off on restart.
- The original in-game Save stays available in the same places, and Continue no longer consumes it. Making a new save or successfully saving at a shrine on the same adventure replaces the earlier resume point.
- Fixed stale tiles at some widescreen edges and kept the USA battle-entry flash full-width. Reduced a small part of widescreen rendering work without changing the rendered frames.
- Added more ahead-of-time coverage, including two European Tantar paths, and incorporated targeted Japanese palette refinements already on main. The European and Japanese Improved 2.2 builds are still partial previews, not finished ports.

### Known issues

- The European Obelisk Dragon Shrine exit crash reported at one endgame checkpoint is not fixed. Gemini will retest it with the original save.
- A fresh Windows install that reports Git is missing while fetching a build dependency may need Git for Windows available on PATH. Existing installs and saves do not need to be deleted.
