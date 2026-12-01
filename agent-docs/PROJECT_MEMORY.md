# BOF1R — Unified Project Memory

**Every agent working on this project reads this file FIRST and updates
it with every change.** It is the single shared memory for the project
(Muse, Codex, OpenCode, DeepSeek Harness, and any other agent), so the
same problems are never solved — or repeated — twice.

Update rules:
- Work on ONE specific task at a time — no parallel agents on
  different fronts (user-set 2026-11-30).
- Update this file right after every major finding, not just at the
  end of a session.
- When you change something, add it under "Current state" with the date
  and the commit hash.
- When something fails, add it under "Dead ends & lessons" with what was
  tried and the evidence. A dead end recorded here is never retried.
- Keep claims honest: only write "verified" for things checked by
  building/running AND looking at the result (see Validation below).
- Topic details live in the other agent-docs files; this file is the
  index and the memory.

## The project
Breath of Fire (GBA) "Improved" — Windows recompilation.
- Repo: https://github.com/Adeelshah001/bof1-Recomp (branch main)
- On the user's PC it lives as a local git clone at C:\Projects\bof1-Recomp
- Stack: GBARecomp (mstan/gbarecomp) v0.4.1, pinned commit
  c1a5fda36fb41c2fcba6c901692006ac69d50555. Build via
  start_bof1r_recomp.ps1 (VS x64 + CMake + Ninja): framework in
  LocalBuild\gbarecomp, recompiler output LocalBuild\BOF1R_Recomp,
  exe lands in the project root.
- A GUI launcher (launcher\launcher.cpp → BOF1R-Launcher.exe) handles
  update checks and rebuilds; see LAUNCHER.md.

## Hard rules (set by the user — do not break)
- NEVER delete anything in this project without his explicit permission.
- ONE build and ONE exe in the root, holding ALL changes. No side builds.
- The user supplies game files from his own legally obtained copies.
  No ROMs/BIOS/exe/saves in the repo, ever. Never download ROMs.
- Git/framework work stays on LOCAL DISK. Google Drive sync served git
  stale file contents and was the root cause of repeated patch failures;
  the Drive folder now keeps masters only (saves, ROM zip, patch 7z,
  BIOS, icon).
- Validation: every change gets BOTH a code check and a visual check,
  and visual claims must be pixel-measured, not eyeballed. Changes must
  work on Windows, not just Linux (cross-compiler syntax checks, no
  Linux-only APIs in repo files, patch-apply checks on a fresh clone).
- Priorities (2026-11-30): 1) optimization — DONE. 2) widescreen battle
  maps — IN PROGRESS. Everything else is parked until he raises it.
- Save states: allowed in test rigs only. The SHIPPED game has its
  save-state keys (F1–F9) and State menu removed — keep them removed.
- phase2_updates\ is OLDER than the root files. Never follow its
  "copy over root" instruction — it would regress the build.

## Verified facts
- Stock USA ROM SHA-1 b30533f68037b47d5439bab0182169e4a643a38d (4,194,304 B)
- Improved-patched ROM SHA-1 9344dcd2c815e6a5f54ead51dc45d734c3141506
  (the IPS inside the "2.4" archive is labelled 2.2 — known, unresolved)
- BIOS SHA-1 300c20df6731a33952ded8c436f7f186d25d3492
- The build extracts the stock ROM from root "Breath of Fire (USA).zip"
  and the IPS from root "Breath of Fire Improved (GBA) - RHDN 3214.7z"
  on every run. Those archives + BIOS are untracked user-side inputs.
- Framework patches are applied by the ps1 in this order:
  stage2-overlay (line-ending-fixed copy — a fresh clone fails without
  it), hidden-title-startup, wide-blank-margins, live-widescreen-toggle,
  bof1r-fixes, bof1r-wide-perf.
- Normmatt's disassembly (bof-src) is of the EUROPEAN (En/Fr/De) ROM,
  not USA. Same logic, function for function, but ADDRESSES DO NOT
  CARRY OVER — never lift a bof-src address into USA work; re-derive
  it from the USA ROM (objdump) or the generated C.

## Current state (what is in the build)
- game.toml reconciled: the IWRAM audio mixer entry 0x030054B0 was
  REMOVED (baking it breaks HQ audio — it stays interpreter/self-heal);
  the 0x030056BC source entry kept; phase 2's 6 verified jump tables
  restored (9 tables / 25 extra functions). See RECONCILIATION.md.
- Fix pack: save states removed from the shipped game; fast-forward
  silence fixed (audio was muted by design during FF); save/shrine
  slowdown fixed (self-heal writes debounced to 1 per 2 s).
- Optimization DONE (see OPTIMIZATION.md): healed code compiled with
  GCC 16.2 (winlibs, staged beside the exe) instead of TCC; game
  library /O1 → /O2; fast-forward 2× → 4×.
- Field widescreen v5: sides decided per layer, with "torn" judged
  relative to each layer's own density (v4 falsely vetoed towns and
  interiors because the sparse roof/sign overlay layer looked torn).
  Verified pixel-measured in town, interior, shrine, overworld.
- Battles: mirror-continuation is live (commit f0b25e54) but SUPERSEDED
  — the user rejected the mirrored look. Generated wide scenes replace
  it; see BATTLE_TERRAINS.md. Starting-area set is done (4/4).

## Parked
- Native audio hook (mp2k): the framework detects this game's sound
  driver and an uncalled native mixer exists, but the per-game adapter
  is NOT built. Design: MIXER_NATIVE_HOOK_DESIGN.md. Do not start until
  priorities 1–2 are done and the user raises it.
- A 3-layer release setup (working build / stable build / GitHub
  releases / release-manager program, like his DWG2Recomp) comes LATER —
  only when he shares the details.

## Battle terrains (summary — full detail in BATTLE_TERRAINS.md)
- Decision: generated wide scenes per terrain, game centre byte-exact.
- Catalogue: 49 reference panels ≈ 15–20 distinct grounds; the rest
  are tints/wall variants. Animated water/lava/torch sheets not yet
  catalogued.
- The ground is built fresh each battle: fixed base + decorative patch
  roll. Bright palette stored RAW at ROM 0x1a1e7c (one of 55 palette
  blocks at 0x1a0c7c–0x1a7a7c); the dark variant is COMPUTED
  (red same, green −5, blue −6). Tiles stored RAW at ROM 0x15e33c,
  shared with the field tileset. Palette banks: plain = bank 3,
  water = bank 4, rocky water-edge = bank 5.
- Builder trace (2026-11-30, static analysis — full detail in
  ~/workspace/bof-drive-assessment/tools/BATTLE_BUILDER_TRACE.md):
  the ground is NOT built by the battle code (battle.s) — it is built
  by the engine/scene loader (USA 0x0800xxxx–0x080Bxxxx), the same
  machinery that loads field scenes. No pool in the battle code region
  references VRAM BG2, the tilemap staging buffer, or the palette
  shadows; all 36 staging-buffer and 78+69 palette-shadow users are
  engine-side.
- Palette loading (USA, read from the ROM): one-bank loader at
  0x0802411C copies 32 B (one 16-colour bank) verbatim via CpuFastSet
  from ROM anchor 0x081A0E7C + byte offset into palette shadow A
  (EWRAM 0x02020FC0), then mirrors A → shadow B (0x020211C0). Callers
  pass raw byte offsets; the grassland scene palette sits at
  anchor + 0x1000. A byte-stream scene decoder at USA 0x08028D14
  (CpuFastSet chunks sized (byte & 0x7F) << 3 words) is the likely
  tile/tilemap emitter — battle path not yet isolated.
- The game's small RNG: 4-byte state at IWRAM 0x03000800 (EU
  sub_8002830). Whether the patch roll uses it is unproven.
- RAM hunt closed (2026-11-30): no map buffer in EWRAM (chunk-
  boundary watch), no selector byte, and the 0x02018C00 ≤3-valued
  field is a working buffer whose edits never reach a battle
  (details under Dead ends). The builder's input must be traced in
  the code, not in RAM.

## Dead ends & lessons (never repeat)
- No RAM selector byte picks the battle background (7 candidates poked,
  zero effect). The scene is read from map data at battle start.
- The map is NOT in EWRAM/IWRAM as a tile-ID grid (4 pattern searches
  empty). EWRAM 0x02018C00..0x02019150 is a FALSE lead — proven by an
  identical-input control run producing the identical battle. Battles
  re-rolled from a state are DETERMINISTIC: any proof needs an
  identical-input control, or a dice-roll difference will fake a win.
- Chunk-boundary watch (2026-11-30): full-EWRAM dumps every ~8 tiles
  while walking the open overworld — crossing 128/256-px grid lines
  changes NOTHING map-shaped in EWRAM (4 battle-free pairs, ≤71 B
  non-audio each vs a 22 B stationary baseline). No RAM chunk buffer
  exists; the map streams from ROM. The only large EWRAM rewrites on
  the overworld are the battle-exit scene reload (fixed signature,
  incl. the 0x02019FC0 2 KB and 0x0201AFC0 4 KB buffers). Detail:
  tools/MAP_BUFFER_NOTES.md in the assessment workspace.
- The 0x02018C00 field retested ACROSS a map transition (2026-11-30):
  a fill survives ENTERING a town (the field is not reloaded at map
  entry) but is erased by the exit/overworld reload, and the
  edit-vs-control battles came out byte-identical (same screenshot,
  palette and VRAM hashes). The field is a load-path-dependent
  working buffer. Lead closed from both directions.
- Palette traps: dumps taken mid-fade read +5 on every colour; settled
  live battles read +5 on the RED channel vs theory. Settle ~400
  frames; compare live-vs-live only.
- No pointer to the palette table base (0x1a0c7c), the grassland block
  (0x1a1e7c), or the grassland tiles (0x15e33c) exists anywhere in the
  USA ROM — all access is anchor 0x081A0E7C + computed byte offset.
  Don't hunt for direct pointers again.
- The EWRAM 0x02019FC0 tilemap clear (EU sub_80CE018, fills it with
  0xF1FF) is a magic-animation scratch clear, NOT the ground builder.
- The dark-palette tint is NOT in the palette bank loader (it copies
  verbatim) and there is no 0x7C00-mask colour math anywhere in the
  disassembly. Tint location still open — next candidates are engine
  palette passes over the shadows / writers of shadow B.
- The title/quick-save flow must be driven VISUALLY step by step —
  blind key sequences land in the attract-mode loop.
- Test-rig input: run_frames ignores input unless set_keyinput carries
  the held value first.
- /tmp is wiped between sessions — keep captures, states and dumps in
  the workspace, never only in /tmp.
- The first grassland battle wiring was claimed "verified" from a
  thumbnail while its margins measured 100% black (user caught it).
  Hence the pixel-measure rule above.

## Next steps
1. Battle terrains: find how the builder reads map data — (a) DONE,
   negative: no EWRAM chunk buffer (overworld chunk-boundary dumps
   show no map-shaped change while walking); (c) DONE, negative: the
   0x02018C00 field is erased by map transitions and its edits never
   change a battle (byte-identical control). Remaining route is (b):
   trace callers of the USA stream decoder 0x08028D14 and the
   0x081A0E7C-pool loader functions to find the battle-start call and
   the area key it keys on. Then capture each terrain as the game
   renders it and generate the wide versions.
2. Wire generated scenes into battles per terrain (replaces mirror).
3. After 1–2: remind the user about the parked native audio hook.
