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

## WIRING — DONE (2026-12-01)

The wide scenes are wired into the build, replacing mirror-continuation
as the primary battle margin source (mirror stays as the fallback).
All 193 scenes (108 bright looks + 85 dark twins) are covered by one
data set, because dark twins share their bright sibling's tilemap.

### How it works
- Code: `src/battle_view.h` (identification + provider branch) and
  the generated `src/battle_looks_data.h` (generator:
  `agent-docs/tools/wiring/gen_battle_looks.py`, run in the
  assessment workspace over the fixed trace-#10 pipeline).
- Identification at battle entry: MAP_ID from the scene record
  (IWRAM 0x03002484) and the script byte from scene record +0xAB
  (IWRAM 0x0300248B — the cell the trace #10 captures verified
  in-battle) select the look through a pair table built from
  BATTLE_CONFIG's enumeration (8,238 path adds, 7,887 unique
  (map, byte) pairs, per-look counts checked against the
  manifest). Before engaging, the runtime hashes the live BG2
  centre window (FNV-1a-64 over the 30x20 entries) and requires
  an exact match with the look's centre hash — a wrong or stale
  identification can never engage. Identification retries for
  ~90 frames after latch while the entry settles.
- Margins: the provider returns the look's extended-tilemap
  entries for window cols -4..-1 and 30..33 (map rows 0..31).
  Only tilemap ENTRIES are shipped — no tiles, no palettes, no
  ROM data. The PPU renders them with the live battle's own
  VRAM tiles and palette RAM.
- Palette / day-night states (trace #9): because margins render
  through the live palette, they match the battle's palette in
  EVERY cycle state — plain (W 0), sunset (W 0x18A0 + red add),
  deep-night (W 0x14A8), dark (W 0x18A0, red add 0) — with no
  per-state data. The dark twins need no separate entries: same
  tilemap, and the live palette already carries the blend.
- Fallback: unmapped pairs (scripted/dynamic battles), hash
  mismatches, and `GBARECOMP_BOF1R_BATTLE_AUTHORED=0` all use
  the previous mirror-continuation unchanged. Margins are never
  black. `GBARECOMP_BOF1R_BATTLE_WIDE=0` still disables the
  battle latch entirely.
- Only BG2 (the ground) is affected; UI/decal layers, the enemy
  strip and sprites stay live, as before.

### Data sizes
72,928 bytes total, compiled in as constexpr arrays:
margin entries 55,296 B (108 looks x 32 rows x 8 cols x u16),
centre hashes 864 B, pair table 16,768 B (offsets + byte/look
arrays). The header is 271,329 bytes of generated C++ source.

### Validation (Linux rehearsal build + TCP rig, field spot,
MAP_ID 0; identical-input control = the previous mirror build)
- Determinism: control and wired runs of the same input sequence
  produced byte-identical VRAM and palette dumps; field screens
  before and after the battle differ in 0 px; the battle centre
  differs in 0 px. Only the margins change.
- Plain state (cycle idx 2, W 0, red add 0; live ground palette
  = recipe): margins match the approved bright wide PNG of
  look 23 at 0 px on both sides; 0% black.
- Sunset state (W 0x18A0, red add 5): margins match the look's
  wide scene rendered with the live VRAM + live palette at 0 px
  on both sides.
- Dark state (saved dark battle; W 0x18A0, red add 0): margins
  match the live-palette render at 0 px on both sides. Against
  the delivered dark-twin PNG the east margin is 0 px and the
  west margin differs in 712 px — fully attributed to the bank-4
  water palette-cycle phase (the differing pixels are a pure
  rotation among the 3 cycling water shades, confined to the
  water-edge rows): the twin art keeps its sibling's phase, the
  live battle runs its own. Not a wiring difference.
- Second look end-to-end: battle-arg override to script byte 0
  identified look 1 from the scene record; margins 0 px vs the
  live-palette render on both sides.
- Fallback: with GBARECOMP_BOF1R_BATTLE_AUTHORED=0 the same
  inputs reproduce the control build's battle frame at 0 px
  over the full frame (mirror path untouched).
- Battle exit back to the field is clean (field-after frame
  0 px vs control). Windows target: x86_64-w64-mingw32-g++
  -fsyntax-only over src/main.cpp is clean. No framework patch
  changed, so no fresh-clone patch check was needed.
- Not directly rig-tested: town/interior screens (the field
  code path is untouched and overworld field frames are
  pixel-identical; the battle latch requires the battle IO
  signature those screens never produce) and looks other than
  23 and 1 (identification and margins are table-driven from
  the same gated data for all 108; the generator re-rendered
  all 193 wide PNGs from the shipped entries' source grids at
  0 px before emitting the header).
