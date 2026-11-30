# Battle widescreen — plan (plain words)
Goal: battles fill the wide screen (284x160) instead of black bars on the sides.

## Why battles need new art
Walking-around areas are bigger than the screen, so widescreen just shows more.
Battle backgrounds are single pictures made exactly screen-size (240x160).
Nothing exists past the edges, so the extra width has to be drawn.

## UPDATE 2026-11-30 — the grounds are NOT fixed pictures
Extraction pipeline works (emulator + video-memory pull, pixel-perfect).
First grassland background captured clean. BUT: a second grassland battle
produced a DIFFERENT ground layout (same grass/dirt tiles, different
arrangement). So the game builds the battle ground from terrain tiles per
battle — there is no fixed set of background pictures to extend.
PINNED DOWN (same-spot twin test, 2026-11-30): the tile graphics are
byte-identical across battles and the ground's main layout (grass/dirt
patches) is FIXED per terrain — one sample matched the first battle's
ground exactly. Only a few small decorative tiles vary per battle (a water
edge here, rocks there). So: extend the fixed base ground per terrain; the
side strips follow the same base + sprinkle approach. Either way the widescreen approach changes: instead of
extending finished pictures, extend the ground the same way the game builds
it — more of the same terrain tiles on each side. The tilemap the game
builds is already 256 px wide (screen shows 240), so a small part of the
extra width exists; the rest needs the ground built wider, or the extra
strips generated from the same tiles beside it.

## Steps (original picture-based plan — superseded by the update above)
1. **Collect every battle background.**
   One per type of place (grass, forest, desert, cave, inside, underwater, etc.).
   Get clean copies with no fighters or menus on top — either by capturing a
   battle with the fighters hidden, or by rebuilding each picture from the
   game's own graphics data (the Drive folder has the game's graphics files).
   First job is just counting how many there are. Expected: a small set, not
   hundreds.
2. **Extend each picture.**
   Add a 22-pixel strip on the left and right (240 -> 284 wide), drawn to match
   the original art and colours. AI outpainting for the first draft, hand
   clean-up after. Adeel approves each one before it counts as done.
3. **Put the wide versions in the game.**
   Simplest safe way: the game still draws the middle exactly as it does now.
   Only the two side strips come from the new art, and only during battles.
   That keeps spell flashes, screen shakes and damage effects working as-is.
   Watch out for: full-screen spell animations that move the whole background —
   during those, fall back to black bars for that moment if the strips look wrong.
4. **Test every background.**
   For each place type: start a battle, check the middle matches the original
   game pixel-for-pixel (same check used for the field), and check the new
   sides blend in with no visible seam.

## Order of work
- Step 1 first (count + collect). Everything else depends on how many there are.
- Then ONE background end-to-end (steps 2-4) as a sample for Adeel to approve.
- Only then do the rest, in batches.

## UI + portrait extraction (started 2026-11-30, for later upscaling)
Saved locally under `assets/from-decomp/` from the game's own project files:
- Portraits: 3 sheets (large / medium / small) — every character portrait is in
  these; slicing them into single portraits happens when upscaling starts.
- Fonts: 5 sheets, including the menu font.
- Item icons: 1 sheet.
- UI pieces: dialogue box tiles, "please wait" graphic.
- Full screens: title screen, ending, publisher logos.
Still inside the game file (not pre-extracted anywhere): battle backgrounds,
menu/battle window frames, character and enemy sprites. Those come out in
step 1 above, from the running game or by decoding the game data directly.

## Not doing
- No mirror/stretch tricks (already rejected on Mega Man).
- No changes to fighters, menus, or battle behaviour — background only.
