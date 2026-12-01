# Battle terrains — widescreen battle maps status

Last updated: 2026-11-30 (evening)

## Decision
Battles use GENERATED wide scenes (game centre kept byte-exact, sides
generated), per terrain. The mirror-continuation build (commit f0b25e54)
stays live only until the generated scenes are wired in — the user
rejected the mirrored look.

## Done
- Starting-area set COMPLETE (4/4): grassland plain, grassland
  water-edge, cliffs (dark) water-edge, cliffs plain. 284x160 PNGs.
- Terrain catalogue COMPLETE: The Spriters Resource "Battle Backgrounds
  (Static)" sheet (SNES rip, same art as GBA) has 49 panels, but only
  ~15–20 distinct grounds — the rest are the same grounds re-tinted or
  with different walls. Groups: rocky cave (6+ tints), grassland
  variants, boulder dirt, snow, desert sand, forest clearing (day AND
  night), stone/tile dungeon floors (many wall styles), carpet floors
  (green/purple), red-carpet room, wood plank floors, blue-flower/bamboo
  tile floors, stone platform, dirt+grass+stream, red-brick lava floor,
  sky/clouds (flying battles). Animated water/lava/torch variants are on
  3 separate sheets, not yet catalogued.

## How the game builds a battle ground (measured)
- Built fresh at every battle from the current area: fixed base layout
  + a decorative patch roll (~30% of visible cells differ between two
  fights on the same terrain). Grounds do not animate except water
  (palette entries 76–79 cycle).
- Battle layout in VRAM: DISPCNT 0x3F00, BG2 tilemap at VRAM 0x800,
  tiles at VRAM 0x4000, BG2 scroll (264,0).
- Bright grassland palette is stored RAW in the Improved ROM as a
  512-byte block at 0x1a1e7c (bank 3 at +96). It sits in a run of 55
  consecutive 512-byte palette blocks at ROM 0x1a0c7c–0x1a7a7c.
- The DARK (cliffs) palette is NOT stored — it is computed from the
  bright one: red unchanged, green −5, blue −6 (clamped at 0), exact on
  all 16 bank-3 colours.
- Battle tiles are stored RAW (uncompressed) in the ROM: grassland
  tileset starts at 0x15e33c (sequential 32-byte tiles). Battle grounds
  REUSE the area's field tileset — there is no separate battle
  graphics table.
- Ground palette banks: plain scenes use bank 3 only; water tiles use
  bank 4; rocky water-edge tiles use bank 5.

## Dead ends (do not repeat)
- No RAM selector byte: 7 candidate bytes from a bright-vs-dark RAM
  diff were poked to dark/bright/other values before a deterministic
  battle; none changed the background. The scene is read from map data
  at battle start.
- The map is NOT held in EWRAM/IWRAM as a metatile-ID grid in any
  tested layout (4 pattern searches vs the VRAM ground pattern came up
  empty; walking changes only ~3.6 KB — actors + audio). A byte field
  at EWRAM 0x02018C00..0x02019150 looked promising but was a FALSE
  lead: an identical-input no-edit control produced the byte-identical
  battle. Any future proof needs an identical-input control, because
  battles re-rolled from a state are deterministic — different inputs
  = different roll = different patches.
- Palette dumps taken mid-fade read +5 on every colour; live-triggered
  battles settle at +5 on the RED channel vs theory. Settle ~400
  frames in-battle and compare live-vs-live only.

## Next routes
1. Walk to the open overworld and dump memory across a map-chunk
   boundary — the loader's buffer should visibly refresh there.
2. Trace the background builder in the disassembly (Normmatt bof
   asm/battle.s) / generated sources: what selects palette block,
   tileset, and the patch roll.
3. Retest the 0x02018C00 field with edit → map transition → battle.

## Wiring (later, blocked on the full terrain set)
Generated scenes replace mirror-continuation in battles, selected per
terrain — identification at minimum by palette (bright vs dark).
