# BOF1R overworld map buffer hunt — notes (2026-11-30 evening session)

Goal: find the RAM map buffer the battle-ground builder reads, and prove a
battle terrain can be forced by editing the tile under Ryu's feet.
**Status: buffer NOT yet located; POC not yet achieved.** Everything below is
measured on the TCP rig (port 8941) from the dumps in
`assets/battle-backgrounds/captures/`. Scripts are in this `tools/` folder.

## Infrastructure lessons (cost real time — do not relearn)

- `Client.run()` / raw `run_frames` input is IGNORED unless `set_keyinput`
  carries the held value first. Pattern that works:
  `set_keyinput(value=0x3FF & ~bit)` then `run_frames(n, value=same)`.
  (A first `win_battle` that used `c.run(10,'A')` silently did nothing for
  18,000 frames; with `set_keyinput` the same battle ended in seconds.)
- Both "overworld" save states are in confined spots (see below) — long
  straight walks are impossible from them.
- Position at IWRAM 0x03002AB0 reads GARBAGE during battle (e.g.
  (4011,12140)); that pair is battle state, not a place. Only read it in the
  field.
- Live-triggered battles settle at the THEORETICAL palette **+5 on the red
  channel of every bank-3 entry**, rock-stable for 3,200+ frames (measured).
  The exact theoretical values (e.g. ncand2's) came from a savestate-restored
  battle. For A/B comparisons always compare live-vs-live captures.
  Live dark (dirt) bank3 at the bridge spot:
  `05 01DE 013A 0191 1D56 0CD2 002D 1539 0CD6 08B3 0491 0131 0110 00EE 00CC 00AB`.

## Movement / camera facts (field spot = bridge west end)

- 1 position unit = 1 pixel (pos Δ == BG scroll Δ on every leg).
- Ryu moves in 16-px steps (one metatile). From the bridge spot his range is
  x 2568..2632, y 2412..2428 — boxed in by water/cliffs.
- The "overworld" state (2744,2492) is the shrine-gate alcove (dark cave
  interior look), range x 2664..2776, y 2492..2524. Also boxed in.
- Field layers at the bridge: BG2 (screenbase 0x0000) = ground,
  BG3 (0x1000) = water-pattern underlay, BG0 (0x2000) = sparse overlay
  (tree tops), BG1 (0x3000). ALL layers use charbase 0x4000.
  Layer renders: `captures/layer_BG0..3.png`; semantic (terrain-class) grid
  of BG2 was derived from the render — see `map_semantic.py`. In tilemap
  metatile coords the bridge is at cols 2-3, rows 4-5; Ryu stands at (1,6);
  his world metatile is (161,150) and (161 mod 32, 150 mod 16) = (1,6), i.e.
  the tilemap window is world-aligned mod (32,16) metatiles.

## Dumps taken (captures/)

- `map_ewram_a.bin` / `map_iwram_a.bin` / `map_vram_a.bin` — shrine alcove (step 1 as briefed).
- `mapf_ewram_{a,b,c,d}.bin`, `mapf_iwram_*`, `mapf_vram_{a,b}.bin`, `mapf_pal_a.bin`
  — bridge spot at A (load), B (+48 px R), C (−16 px L), D (+16 px down).
- `mapw_ewram.bin` / `mapw_iwram.bin` — Drogen town (world state, map_id 1).
- `mapbuf_baseline.png/_pal.bin/_vram.bin` — baseline battle, no edits:
  DARK DIRT ground, live-settled palette above.
- `mapbuf_ctrl.*` — control battle (no-op edit, POC input sequence):
  GRASS + dirt-patch ground, bank3 `03 01D4 0130 0187 214C 10C8 0023 192F
  10CC 0CA9 0887 0127 0106 00E4 00C3 00A3` (= the rv7/rv9 palette family).

## What the diffs showed

- Walking within the loaded area changes only ~3.6 KB of EWRAM: actor data
  (~0x020211E0), audio/SoundInfo area (0x0203E660..0x0203ED80), and the PCM
  ring at 0x0203EE90..0x0203FAF0 (SoundInfo 0x0203EB40 + 0x350 — NOT a map
  buffer; values are audio samples). IWRAM churn at 0x030058E0..0x03006120
  is the self-modifying mixer area. **No EWRAM/IWRAM block shifts like a
  scrolled map window, and no large block stays static-but-different in a
  map-shaped way** (block test vs two other maps: only noise + the audio
  areas + two tilemap-sized constant fills at 0x02019FC0 (0xF1FF×1024) and
  0x0201AFC0 (0x8040×2048 in this scene only)).

## Searches that found NOTHING (do not repeat as-is)

All against the field-spot EWRAM/IWRAM dumps, pattern = VRAM BG2 ground:
1. Exact equality pattern of flip-invariant metatile signatures, 10×10
   window, u8/u16, strides 16..512, both orientations — no hits.
2. Scoring search vs a semantic-class grid (grass/water/dirt/stone/tree),
   11×16 window, sampled EQ+NE pairs — best ~84% in a false-positive
   cluster around 0x02019000..0x0201A400 (small-value noise field, see
   below); no geometry pinned.
3. NE-only search with all 16 row rotations — 300/300 NE hits in many
   places but EQ ≈ 9/120 → high-entropy false positives.
4. Chunk-style search: small windows (bridge 6×4, landmass 8×8), strides
   4/8/16/32/64 — nothing ≥92%.

Interpretation: the field map is probably NOT held in RAM as a metatile-ID
grid in any of these layouts (may be streamed/decompressed per tile from a
compressed form, or held in a chunk layout with per-chunk headers, or the
visible window is rebuilt from a much coarser source — see next section).

## The one unexplained structure (lead for next time)

- A byte field at **0x02018C00..0x02019150** (core; wider extent
  ~0x02017200..0x02019150 at lower stability) with **all values ≤ 3**,
  blobby spatial correlation, 100% identical between the field and both
  in-battle dumps, ~21-39% equal to the same addresses on other maps,
  static while walking. Map-specific, battle-persistent, 4-valued.
- CONTROLLED TEST (scripts `map_poc_field.py` / `map_poc_control.py`):
  filling the core with 0x02 produced a grass battle — but the no-op control
  with identical inputs produced the IDENTICAL grass battle (same palette,
  byte-for-byte). **The fill changed nothing; the grass battle was a
  different deterministic roll caused by the pre-walk inputs.** The field is
  therefore NOT (directly, at battle-start time) the battle-ground source —
  or it is only read at map-load time. A stronger future test: edit it, then
  force a map reload (cross a map transition) before battling.
- Baseline-vs-control also proves: at the bridge spot, different input
  sequences roll at least two grounds — dark dirt (baseline sequence) and
  grass+dirt-patches (pre-walk sequence). Any future POC must use a control
  with identical inputs, like `map_poc_control.py` does.

## Chunk-boundary watch + field retest (2026-11-30, later session, port 8942)

### Navigation (new facts)

- bof1r_world.state loads into Drogen town (3720,50348), map 1 (not the
  inn). 6× DOWN-16f exits to the overworld at (2744,2492) — the
  shrine-gate pocket.
- BFS of the pocket + surroundings (nav_bfs.py, nav_bfs_result.json):
  176 nodes, x 2568..2792, y 2352..2524 — pocket, bridge (x 2568..2632,
  y 2412..2428) and north bank are ONE connected area; no other exit.
  The pocket's south row (y≈2492) is encounter-free; battles occur on
  the bridge / north bank. New states: states/nav_pocket.state (pocket
  spawn), states/nav_north.state (north bank, (2616,2352)).
- Drogen re-entry trigger: stepping DOWN from (2740,2492) lands at
  (3720,50508), map 1. Exit = DOWN ×~5-6 from there.
- Traps: (1) after a town round trip, blind recorded paths stop
  reproducing (eaten/shifted steps during scene-reload settle) — steer
  by position feedback (waypoints) after transitions. (2) A battle can
  manifest a few frames AFTER the step that triggered it; until it
  finishes, pos reads the garbage pair (4011,12140). Check in_battle
  after a short settle; never dump mid-transition.

### Job 1 — chunk-boundary watch: NEGATIVE

- Method: full-EWRAM dumps every ~8 tiles on three walks from the
  north bank (chunk_walk.py, chunk_walk2.py, chunk_east.py; dumps
  chunk_ewram_00..04, chunk2_s00/s01/w00/w01, chunkE_00..03; analysis
  chunk_diff.py / chunk_diff_all.py). A single 40-tile straight line
  was not achievable — a forest band (y≈2172..2284) blocks north and
  the east trek oscillated inside it — but the total walked path
  exceeds 40 tiles, with 13 dumps and ~22 tiles of net NE displacement
  in the east trek plus ~10 tiles N in walk 2.
- Stationary baseline (600 idle frames): 3,347 B changed, all but
  22 B in the audio zone (≥0x0203E000; the PCM ring
  0x0203EE90..0x0203FAF0 fully churns between any two dumps).
- FOUR battle-free walking pairs, crossing 128/256-px grid lines on
  both axes (y=2304 twice, y=2176, x=2688): +128N, +156N, +64N,
  +150NE. Each changed only 24–71 B outside the audio zone
  (palette-shadow flicker at 0x02021009..0x0202126F + 2 B at
  0x0202DE84), with ZERO ranges ≥48 B. **Crossing a chunk boundary
  changes nothing map-shaped in EWRAM. There is no EWRAM map buffer
  and no chunk-load event while walking** — the renderer streams from
  ROM and updates VRAM without an EWRAM staging grid.
- The only large EWRAM rewrites on the overworld are the BATTLE-EXIT
  scene reload, and only when the scene state at battle exit differs
  from the last load (two far-apart battle pairs share the signature;
  a 0-px battle pair shows almost none of it): 0x02005A0C..0x02006291
  (~2.1 KB), 0x02006D12..0x02006DD2 (192 B), 0x02011DA0..0x02011EE0 and
  0x020127A0..0x020128E0 (320 B each), strided ~74 B records every
  0x80 at 0x020191B2..0x0201967C (just above the lead field),
  0x02019C80..0x02019D00 (128 B), 0x02019FC0..0x0201A7C0 (2,048 B),
  0x0201AFC0..0x0201BFC0 (4,096 B), 0x020211D6..0x020212C0 (~234 B),
  0x0202A2C0..0x0202A3C0 and 0x0202A6C0..0x0202A7C0 (256 B each).
  Scene-load/battle machinery — the clean pairs prove walking never
  touches any of it.

### Job 2 — 0x02018C00 field retest WITH transition: NEGATIVE (lead dead)

- Script job2_transition.py (edit|ctrl), identical inputs in both
  arms; the control writes back the original bytes with the same
  chunking. Sequence: pocket spawn → fill (or no-op write) → Drogen
  round trip → waypoint-steered walk to the north bank → pacing
  battle → capture.
- Field lifecycle, measured: at pocket spawn the field reads
  hist {0:414, 1:41, 2:697, 3:208}. After the 0x02 fill: {2:1360}.
  **Inside Drogen it still read {2:1360} — map ENTRY does not reload
  the field.** After exiting back to the overworld it read
  {0:623, 1:153, 2:159, 3:425} in BOTH arms — the exit/overworld
  reload rebuilt it and erased the edit, and the rebuilt contents
  differ from the savestate-loaded contents, so the field is a
  load-path-dependent working buffer, not static per-map data.
- Battle A/B: both arms replicated exactly (same waypoint positions,
  same 2 transit battles on the north-bank passage, same final
  battle). Captures mapbuf_job2_edit.* and mapbuf_job2_ctrl.* are
  BYTE-IDENTICAL — PNG md5 af75029dbe5227d6378e34f8e0505871, palette
  md5 3e4a23938aba05654fcfa5f6068e5d7f, VRAM md5
  92085b8aa21a3c5890b092de7ca2248f; 0/45,440 pixel diff. Ground =
  dark dirt; bank3 = the theoretical dark set (0000 01D9 0135 018C
  1D51 0CCD 0028 1534 0CD1 08AE 048C 012C 010B 00E9 00C7 00A6) in both.
- Verdict: with the earlier no-transition fill test also negative,
  the field is closed from both directions — an edit that survives to
  battle time does nothing, and an edit carried across a transition
  is erased by the reload before any battle. It is not the
  battle-ground source and not an edit channel.

### Where the hunt stands now

- All RAM routes are closed: no EWRAM map buffer (Job 1), no RAM
  selector byte (prior session), no editable field (POC + Job 2).
  The remaining route is the static one: trace callers of the USA
  stream decoder 0x08028D14 / palette-anchor loaders to find the
  battle-start scene build and the area key it reads (see
  BATTLE_BUILDER_TRACE.md and PROJECT_MEMORY.md).

## Where the hunt stalled / next steps

- The builder's input was not found by data-pattern methods. Next routes,
  in order of expected value:
  1. Mine Normmatt's disassembly `bof-src/asm/battle.s` (53,610 lines) for
     the background-build routine and trace its input pointer; or find the
     field map loader in the recomp's generated sources
     (~/rehearsals/battle1/BOF1R/LocalBuild/BOF1R_Recomp) by looking for the
     code that streams BG2 tilemap columns when the camera moves.
  2. From the world state, walk OUT of Drogen to the open overworld and
     take walking dumps on open grass (both provided states are boxed in);
     a chunk-boundary crossing there should make the loader's buffer
     visibly update a strip.
  3. Retest the 0x02018C00 field with an edit-then-map-transition sequence.
- No ID→scene sweep was run (step 5): it depends on a proven edit channel,
  which does not exist yet.
