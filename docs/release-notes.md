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
