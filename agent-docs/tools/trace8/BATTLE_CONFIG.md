# Battle configuration — every area (trace #8, 2026-12-01)

Full machine-readable data: `BATTLE_CONFIG.json` in this folder.
Renders: `look<NN>_*.png` in this folder (240×160, true colour,
descriptor-6 uniform-zone ground per look).

## The headline numbers

- **85 distinct battle looks** for random encounters (pixel-level:
  same zone type + same referenced tile bytes + same referenced
  palette banks). 8,238 reachable (MAP_ID, script byte) pairs
  collapse into these 85.
- **23 more looks** come only from scripted/dynamic battle bytes
  (boss and story fights) — rendered without a host map's caller-B
  chain; see the caveats. Total renders: **108**.
- 1 look is **PROVEN** against a rig capture (0/38,400 px). The rest
  are **STATIC-DERIVED** from the proven recipe.
- Zone type 62 is the only descriptor-6 zone type no enumerated
  battle byte can produce. 101 distinct script bytes are reachable
  in total; they map to 65 of the 66 zone types.

## How a battle's look is decided (Q1)

Battle start 0x08072CC4 takes a u16 argument; its high byte is the
script byte (setter 0x0807287C, writer PC 0x08072894). The byte sets
the zone type T = ROM 0x08150B3F[byte] (planted in the zone grid)
and the caller-A palette/tile index. (If the word at 0x03004EE8 is
nonzero it replaces the argument; no writer of that word was found
— it appears only in battle start's own literal pool.)

Where the argument comes from:

- **Random encounters** run through the player-update chain
  0x08075214 → 0x08074ECC → per-scene path. The encounter gate is
  ROM 0x08153C15[MAP_ID]: 0 = no battles on that map (13 maps);
  otherwise a game-flag check decides. The scene byte at record
  +0xA0 then picks the path (its writer is unpinned; measured
  values: overworld battle 0, Drogen 2, inn 2):
  - **Path A (+0xA0 = 0):** byte = ROM 0x0815172C[area code], where
    the area code is player-object byte +0x3E — unless the region
    check 0x080754EC fires (byte **4**), or a special case gives
    byte **1** (MAP_ID 287; or area variable == 6 with flag 0xB2
    clear). Reachable path-A bytes: [0, 1, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 14, 15, 26, 37].
  - **Path B (+0xA0 = 3):** per-map branches in 0x0807505C —
    MAP 200 → 44; MAPs 232–235 → 61 or 92 (flag 6); MAP 236 → 63;
    MAPs 171–177 → 35; MAPs 216–223 → 41 or 43 (flag 107);
    MAP 493 → 71 or 99. All other path-B maps use the fallback
    0x080753F0: byte = ROM 0x0815173C[MAP_ID*2 + (area code != 0)]
    (or 98 when the area code is 10, via 0x080753C0).
- **Scripted battles:** 54 call sites pass a constant u16 (parsed
  in `tools/trace8/sites_raw.txt`); 33 distinct bytes:
  [2, 3, 4, 7, 8, 14, 18, 19, 20, 25, 32, 36, 42, 45, 47, 48, 49, 51, 55, 56, 60, 75, 76, 81, 83, 86, 87, 88, 90, 91, 93, 101, 102].
- **Dynamic sites:** byte 0x3A with the area code as low byte
  (0x0801D186); byte 0x52 with low byte 62/63/64 for
  MAP_ID other/269/270 (0x080228F2); byte 0x00 (two sites);
  byte 0x07 (0x08014636); and the generic entry 0x08074C60, whose
  caller is the random-encounter chain itself.

## The tile set (Q2)

Fixed for every battle measured — the record-atlas DMA set
**{10, 11, 12, 13, 15, 16, 17, 37, 38, 39, 114, 164}** plus six
common blocks (0x081B2DE4→VRAM 0x6000, 0x081B3A8C→0x8000,
0x081D89A4→0x9600, 0x081B53AC→0x9920, 0x0818121C→0xADC0,
0x0818205C→0xBC00), on top of the per-map caller-B chain and the
per-byte caller-A chain. The full ROM-run inventory of VRAM
0x4000–0xC000 is byte-identical across 5 independent battle
captures. The issuing code was not isolated: a watchpoint on the
DMA3 destination register for 0x06004A00 never fired, so these
loads do not program DMA3 directly with the destination (a
queued-descriptor mechanism exists at IWRAM 0x03007CF0 for other
battle DMAs). Variation by MAP_ID is therefore asserted from the
mechanism (B and A chains carry all per-map/per-byte variation),
not from a second map's capture.

## Per-area configuration (Q3)

`BATTLE_CONFIG.json` carries all 496 MAP_IDs: encounter gate,
field descriptor, caller-B palette group, caller-B tile chain,
path-B fallback bytes. Grouping rule for the 85 looks: identical
zone type + identical bytes for every tile the ground references +
identical palette in every bank the ground references (banks 1, 2
and 6 never affect the ground; bank 0 is the backdrop).

## Caveats (read before trusting a render)

- **Dark-variant palettes — SOLVED by trace #9 (2026-12-01).**
  The dark palette is not a different palette source: it is the
  recipe palette with banks 3–5 run through the game's palette
  blend engine at battle entry. The blend subtracts a per-channel
  amount W (a BGR555 word picked from ROM table 0x080FB8CA by an
  ambient cycle index byte, EWRAM 0x0202DE82, read by setup
  function 0x0803CDB0) and adds a red level [0x03004E1C]. The
  captured dark state = W 0x18A0 (subtract R0/G5/B6) with red
  add 0 (cycle index 4/5). The same spot also produces sunset
  (red add +2/+5), deep-night (W 0x14A8 = subtract 8/5/5) and
  plain (W 0) battles depending on when the battle starts.
  Recipe proven byte-exact on 5 live battles and pixel-exact
  (0/38,400) on the dark capture. **Dark twins of all 85
  random-encounter looks are rendered as `look<NN>_dark.png`**
  (same numbering; dark state W 0x18A0, red add 0; bank-4 water
  entries at the bright sibling's cycle phase). Cycle
  applicability is proven at the starting area (MAP_ID 0); the
  per-map behaviour of the cycle index was not enumerated, so a
  twin means "this look as fought in the dark state", not a
  promise that every host map reaches that state. Full detail:
  tools/BATTLE_BUILDER_TRACE.md, trace #9.
- Scripted-byte renders (files ending `_scripted.png`) are drawn
  without the host map's caller-B chain and palette, because the
  call sites cannot be mapped to MAP_IDs statically. 13 of the 36
  scripted/dynamic bytes produce looks identical to a random-
  encounter look and are not rendered separately. Of the 23 that
  are: byte 91's ground references tiles 817–847 that only a host
  map's chain supplies (rendered blank there), and bytes
  25, 36, 75, 87, 90, 91, 93, 101 are palette-dependent on the
  host map (their pal_A writes do not cover banks 3–5 fully).
- Real battle windows mosaic up to 4 neighbouring zone types
  around the planted build cell; each render shows the uniform
  ground of the look's own zone type, per traces #6/#7 practice.
- Path-B availability per map depends on the unpinned +0xA0 scene
  byte; the branch maps listed are descriptor 4/5 maps.

## The looks

| # | File | Zone T | Byte (rep.) | MAP_ID (rep.) | (map, byte) pairs | Proof |
|---|------|--------|------|------|------|-------|
| 1 | look01_grassland-dirt-patches_b00.png | 0 | 0 | 0 | 791 | STATIC-DERIVED |
| 2 | look02_grassland-dirt-patches_b00.png | 0 | 0 | 85 | 4 | STATIC-DERIVED |
| 3 | look03_grassland-dirt-patches_b00.png | 0 | 0 | 393 | 2 | STATIC-DERIVED |
| 4 | look04_grassland-dirt-patches_b37.png | 0 | 37 | 0 | 480 | STATIC-DERIVED |
| 5 | look05_grassland-dirt-patches_b37.png | 0 | 37 | 85 | 3 | STATIC-DERIVED |
| 6 | look06_grassland-dirt-patches_b37.png | 0 | 37 | 393 | 1 | STATIC-DERIVED |
| 7 | look07_zone1_b13.png | 1 | 13 | 0 | 489 | STATIC-DERIVED |
| 8 | look08_zone1_b80.png | 1 | 80 | 286 | 1 | STATIC-DERIVED |
| 9 | look09_grassland-sparse-dirt_b01.png | 2 | 1 | 0 | 483 | STATIC-DERIVED |
| 10 | look10_grassland-sparse-dirt_b53.png | 2 | 53 | 422 | 1 | STATIC-DERIVED |
| 11 | look11_grassland-sparse-dirt_b09.png | 4 | 9 | 0 | 485 | STATIC-DERIVED |
| 12 | look12_grassland-sparse-dirt_b21.png | 4 | 21 | 139 | 2 | STATIC-DERIVED |
| 13 | look13_open-water_b03.png | 5 | 3 | 0 | 485 | STATIC-DERIVED |
| 14 | look14_zone6_b07.png | 6 | 7 | 0 | 494 | STATIC-DERIVED |
| 15 | look15_zone6_b19.png | 6 | 19 | 123 | 11 | STATIC-DERIVED |
| 16 | look16_zone6_b95.png | 6 | 95 | 411 | 1 | STATIC-DERIVED |
| 17 | look17_zone7_b33.png | 7 | 33 | 169 | 1 | STATIC-DERIVED |
| 18 | look18_grassland-rocky_b15.png | 8 | 15 | 0 | 481 | STATIC-DERIVED |
| 19 | look19_grassland-rocky_b15.png | 8 | 15 | 85 | 3 | STATIC-DERIVED |
| 20 | look20_grassland-rocky_b15.png | 8 | 15 | 393 | 1 | STATIC-DERIVED |
| 21 | look21_grassland-rocky_b18.png | 8 | 18 | 127 | 1 | STATIC-DERIVED |
| 22 | look22_grassland-rocky_b73.png | 8 | 73 | 478 | 1 | STATIC-DERIVED |
| 23 | look23_grassland-water-edge_b04.png | 9 | 4 | 0 | 483 | PROVEN |
| 24 | look24_dirt-boulders_b05.png | 10 | 5 | 0 | 483 | STATIC-DERIVED |
| 25 | look25_zone11_b14.png | 11 | 14 | 0 | 481 | STATIC-DERIVED |
| 26 | look26_zone11_b14.png | 11 | 14 | 85 | 3 | STATIC-DERIVED |
| 27 | look27_zone11_b14.png | 11 | 14 | 393 | 1 | STATIC-DERIVED |
| 28 | look28_zone12_b11.png | 12 | 11 | 0 | 497 | STATIC-DERIVED |
| 29 | look29_zone12_b23.png | 12 | 23 | 140 | 3 | STATIC-DERIVED |
| 30 | look30_zone12_b29.png | 12 | 29 | 151 | 5 | STATIC-DERIVED |
| 31 | look31_zone12_b38.png | 12 | 38 | 150 | 4 | STATIC-DERIVED |
| 32 | look32_zone12_b85.png | 12 | 85 | 464 | 3 | STATIC-DERIVED |
| 33 | look33_zone13_b08.png | 13 | 8 | 0 | 484 | STATIC-DERIVED |
| 34 | look34_open-water_b10.png | 15 | 10 | 0 | 487 | STATIC-DERIVED |
| 35 | look35_open-water_b22.png | 15 | 22 | 139 | 2 | STATIC-DERIVED |
| 36 | look36_open-water_b74.png | 15 | 74 | 478 | 1 | STATIC-DERIVED |
| 37 | look37_zone16_b17.png | 16 | 17 | 131 | 1 | STATIC-DERIVED |
| 38 | look38_open-water_b06.png | 18 | 6 | 0 | 483 | STATIC-DERIVED |
| 39 | look39_zone19_b26.png | 19 | 26 | 0 | 484 | STATIC-DERIVED |
| 40 | look40_zone20_b31.png | 20 | 31 | 182 | 3 | STATIC-DERIVED |
| 41 | look41_zone21_b30.png | 21 | 30 | 180 | 2 | STATIC-DERIVED |
| 42 | look42_zone21_b52.png | 21 | 52 | 224 | 3 | STATIC-DERIVED |
| 43 | look43_zone21_b66.png | 21 | 66 | 261 | 5 | STATIC-DERIVED |
| 44 | look44_zone21_b79.png | 21 | 79 | 404 | 5 | STATIC-DERIVED |
| 45 | look45_zone21_b83.png | 21 | 83 | 428 | 3 | STATIC-DERIVED |
| 46 | look46_zone23_b35.png | 23 | 35 | 171 | 7 | STATIC-DERIVED |
| 47 | look47_zone25_b41.png | 25 | 41 | 216 | 8 | STATIC-DERIVED |
| 48 | look48_zone25_b43.png | 25 | 43 | 216 | 8 | STATIC-DERIVED |
| 49 | look49_zone25_b100.png | 25 | 100 | 412 | 1 | STATIC-DERIVED |
| 50 | look50_grassland-plain_b12.png | 26 | 12 | 419 | 1 | STATIC-DERIVED |
| 51 | look51_grassland-plain_b27.png | 26 | 27 | 280 | 1 | STATIC-DERIVED |
| 52 | look52_grassland-plain_b40.png | 26 | 40 | 195 | 1 | STATIC-DERIVED |
| 53 | look53_grassland-plain_b46.png | 26 | 46 | 201 | 3 | STATIC-DERIVED |
| 54 | look54_grassland-plain_b92.png | 26 | 92 | 232 | 4 | STATIC-DERIVED |
| 55 | look55_zone28_b16.png | 28 | 16 | 273 | 3 | STATIC-DERIVED |
| 56 | look56_zone28_b44.png | 28 | 44 | 196 | 4 | STATIC-DERIVED |
| 57 | look57_zone28_b51.png | 28 | 51 | 207 | 1 | STATIC-DERIVED |
| 58 | look58_zone28_b62.png | 28 | 62 | 277 | 4 | STATIC-DERIVED |
| 59 | look59_shore-edge_b45.png | 29 | 45 | 205 | 1 | STATIC-DERIVED |
| 60 | look60_zone33_b50.png | 33 | 50 | 206 | 1 | STATIC-DERIVED |
| 61 | look61_zone33_b61.png | 33 | 61 | 232 | 4 | STATIC-DERIVED |
| 62 | look62_zone34_b54.png | 34 | 54 | 228 | 4 | STATIC-DERIVED |
| 63 | look63_open-water_b55.png | 35 | 55 | 287 | 1 | STATIC-DERIVED |
| 64 | look64_zone37_b57.png | 37 | 57 | 257 | 1 | STATIC-DERIVED |
| 65 | look65_zone37_b96.png | 37 | 96 | 415 | 1 | STATIC-DERIVED |
| 66 | look66_zone38_b58.png | 38 | 58 | 433 | 1 | STATIC-DERIVED |
| 67 | look67_zone39_b59.png | 39 | 59 | 258 | 2 | STATIC-DERIVED |
| 68 | look68_zone41_b63.png | 41 | 63 | 236 | 1 | STATIC-DERIVED |
| 69 | look69_zone41_b64.png | 41 | 64 | 237 | 1 | STATIC-DERIVED |
| 70 | look70_zone42_b65.png | 42 | 65 | 238 | 1 | STATIC-DERIVED |
| 71 | look71_zone43_b67.png | 43 | 67 | 264 | 1 | STATIC-DERIVED |
| 72 | look72_zone44_b39.png | 44 | 39 | 193 | 3 | STATIC-DERIVED |
| 73 | look73_zone44_b68.png | 44 | 68 | 417 | 1 | STATIC-DERIVED |
| 74 | look74_dark-woven_b69.png | 47 | 69 | 420 | 1 | STATIC-DERIVED |
| 75 | look75_zone48_b70.png | 48 | 70 | 423 | 1 | STATIC-DERIVED |
| 76 | look76_zone49_b71.png | 49 | 71 | 424 | 2 | STATIC-DERIVED |
| 77 | look77_zone50_b77.png | 50 | 77 | 275 | 1 | STATIC-DERIVED |
| 78 | look78_zone51_b78.png | 51 | 78 | 239 | 1 | STATIC-DERIVED |
| 79 | look79_zone52_b97.png | 52 | 97 | 415 | 1 | STATIC-DERIVED |
| 80 | look80_dark-grassland_b84.png | 54 | 84 | 426 | 5 | STATIC-DERIVED |
| 81 | look81_dark-grassland_b99.png | 54 | 99 | 493 | 1 | STATIC-DERIVED |
| 82 | look82_zone56_b72.png | 56 | 72 | 431 | 4 | STATIC-DERIVED |
| 83 | look83_grassland-plain_b24.png | 64 | 24 | 197 | 2 | STATIC-DERIVED |
| 84 | look84_grassland-plain_b28.png | 64 | 28 | 225 | 1 | STATIC-DERIVED |
| 85 | look85_grassland-plain_b94.png | 64 | 94 | 410 | 1 | STATIC-DERIVED |
| 86 | look86_grassland-rocky_b02_scripted.png | 3 | 2 | — | 0 | STATIC-DERIVED (scripted byte; host map unknown) |
| 87 | look87_grassland-rocky_b20_scripted.png | 14 | 20 | — | 0 | STATIC-DERIVED (scripted byte; host map unknown) |
| 88 | look88_zone17_b25_scripted.png | 17 | 25 | — | 0 | STATIC-DERIVED (scripted byte; host map unknown) |
| 89 | look89_grassland-rocky_b32_scripted.png | 22 | 32 | — | 0 | STATIC-DERIVED (scripted byte; host map unknown) |
| 90 | look90_zone24_b36_scripted.png | 24 | 36 | — | 0 | STATIC-DERIVED (scripted byte; host map unknown) |
| 91 | look91_zone27_b42_scripted.png | 27 | 42 | — | 0 | STATIC-DERIVED (scripted byte; host map unknown) |
| 92 | look92_shore-edge_b47_scripted.png | 30 | 47 | — | 0 | STATIC-DERIVED (scripted byte; host map unknown) |
| 93 | look93_zone31_b48_scripted.png | 31 | 48 | — | 0 | STATIC-DERIVED (scripted byte; host map unknown) |
| 94 | look94_zone32_b49_scripted.png | 32 | 49 | — | 0 | STATIC-DERIVED (scripted byte; host map unknown) |
| 95 | look95_zone36_b56_scripted.png | 36 | 56 | — | 0 | STATIC-DERIVED (scripted byte; host map unknown) |
| 96 | look96_zone40_b60_scripted.png | 40 | 60 | — | 0 | STATIC-DERIVED (scripted byte; host map unknown) |
| 97 | look97_dark-grassland_b75_scripted.png | 45 | 75 | — | 0 | STATIC-DERIVED (scripted byte; host map unknown) |
| 98 | look98_zone46_b76_scripted.png | 46 | 76 | — | 0 | STATIC-DERIVED (scripted byte; host map unknown) |
| 99 | look99_zone53_b81_scripted.png | 53 | 81 | — | 0 | STATIC-DERIVED (scripted byte; host map unknown) |
| 100 | look100_zone65_b82_scripted.png | 65 | 82 | — | 0 | STATIC-DERIVED (scripted byte; host map unknown) |
| 101 | look101_grassland-stream_b86_scripted.png | 55 | 86 | — | 0 | STATIC-DERIVED (scripted byte; host map unknown) |
| 102 | look102_patch-fragments_b87_scripted.png | 57 | 87 | — | 0 | STATIC-DERIVED (scripted byte; host map unknown) |
| 103 | look103_zone58_b88_scripted.png | 58 | 88 | — | 0 | STATIC-DERIVED (scripted byte; host map unknown) |
| 104 | look104_patch-fragments_b90_scripted.png | 59 | 90 | — | 0 | STATIC-DERIVED (scripted byte; host map unknown) |
| 105 | look105_zone60_b91_scripted.png | 60 | 91 | — | 0 | STATIC-DERIVED (scripted byte; host map unknown) |
| 106 | look106_zone63_b93_scripted.png | 63 | 93 | — | 0 | STATIC-DERIVED (scripted byte; host map unknown) |
| 107 | look107_zone61_b101_scripted.png | 61 | 101 | — | 0 | STATIC-DERIVED (scripted byte; host map unknown) |
| 108 | look108_zone17_b102_scripted.png | 17 | 102 | — | 0 | STATIC-DERIVED (scripted byte; host map unknown) |

## Trace #10 correction (2026-12-01) — the renders were scrambled; renderer fixed

The tile-load stack used for every render in this folder was wrong in
VRAM 0xA9E0..0xC000 for all zone types except 9: it filled the region
with byte 4's records {37,38,39,164} plus two fragments of the common
block. True stack (trace #10, proven byte-exact on 65 live captures,
one per reachable zone type): common block ROM 0x8180E3C -> VRAM
0xA9E0 (0x1620 B, every battle), then the byte's caller-A chain in
REVERSED stream order, then a per-zone-type record chain (268 loads /
65 zone types, `CHAINS` in tools/trace8/enumerate3.py). The fixed
`layers_for` reproduces every referenced tile of every zone ground
byte-exact, look 23's proven render is unchanged (0 px), and
assemble(0,4) now matches the pristine capture over the full tile
VRAM (0 bytes differ, 0x4000..0xC000).

**Audit: 102 of the 108 looks above were scrambled** (fixed re-render
differs from the delivered PNG). The only clean looks are **11, 12,
23, 70, 74, 104**. Per-look pixel diffs: tools/trace10/audit.json.
The 85 dark twins inherit the scramble. Some zone names in the table
were assigned from scrambled renders and do not describe the fixed
scenes (e.g. T=5 "open-water" renders as desert; T=19 is a sandy
shore). This folder has NOT been re-rendered yet — it waits for the
user's verdict on the fixed look 1 (proof set in
tools/trace10/proof/: looks 1, 39, 33, each 0-diff against a live
capture of its own config).
