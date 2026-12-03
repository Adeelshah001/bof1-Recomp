# Recomp Menu — User Spec (2026-12-02)

The user's design for the BOF1R Recomp Menu (milestone #5). Work on it
independently of #4 or any release schedule. This supersedes the framework first pass documented in
RECOMP_MENU.md where the two differ: that prototype (recomp-ui overlay,
F1 / Start+Back) is the inventory to build on or replace, not the target
look or controls.

## Look
- Build the menu from the game's OWN menu-box drawing elements: extract
  the exact graphics the game itself draws its menus with. The Recomp
  Menu must look exactly like the game's menu boxes — no foreign UI kit.
- Menu-specific frame tiles, text, highlight and cues are read from the
  validated local game ROM. General HUD assets and portraits are separate
  from this milestone. No raw game assets are checked in.

## Controls (per DWG2Recomp)
- R2 hold = fast-forward (momentary, only while held).
- L2 press = toggle the Recomp Menu. Match the stock menu appearance:
  blend the panel like the original game and keep labels/highlight opaque,
  rather than applying uniform 50% opacity to the overlay.

## Contents (for now)
- Widescreen on/off toggle.
- Fast-forward on/off toggle.

## Sound
- Extract the game's own menu select/cursor sound effects and use them
  for menu navigation and confirm — not substitute beeps.

## Approach
- First inventory Codex's existing framework Recomp Menu work
  (RECOMP_MENU.md + the framework patch) and build on or replace it to
  meet this spec.
