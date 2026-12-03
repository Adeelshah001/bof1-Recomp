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
- Prerequisite extraction (not yet done as of 2026-12-03): the game's
  UI/HUD/menu-box elements and the menu cursor/select sound effects.
  No extracted menu/HUD assets exist in the repo yet.

## Controls (per DWG2Recomp)
- R2 hold = fast-forward (momentary, only while held).
- L2 press = toggle the Recomp Menu, shown at 50% opacity over the game.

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
