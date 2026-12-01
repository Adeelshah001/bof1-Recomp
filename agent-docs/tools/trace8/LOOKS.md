# Battle looks — the definitive list (trace #8, 2026-12-01)

This file supersedes the trace #7 battle table below it. Trace #8
enumerated every battle configuration in the game (see
`assets/battle-backgrounds/battlelooks/BATTLE_CONFIG.md` for the full
method, the per-area table in `BATTLE_CONFIG.json`, and the caveats).

**85 distinct battle looks** for random encounters, plus **23**
scripted-battle-only looks = **108 renders** in
`assets/battle-backgrounds/battlelooks/`. A "look" is pixel-level:
zone type + the exact tile bytes and palette banks the ground
references. One look is proven against a rig capture (0/38,400 px —
the starting-area look, zone 9 / byte 4); the rest are static-derived
from that proven recipe. Dark-land battles additionally use a
remixed palette the recipe does not produce (bank 3 = bright bank 3
with green −5, blue −6) — see BATTLE_CONFIG.md caveats; the affected
looks have dark palette twins not yet rendered.

Grouped by zone type (names carried from the trace #7 survey where
the zone was identified there):

| Look family | Zone T | Looks | (map, byte) pairs | Files |
|---|---|---|---|---|
| Grassland, dirt patches | 0 | 6 | 1281 | `look01_grassland-dirt-patches_b00.png`, `look02_grassland-dirt-patches_b00.png`, `look03_grassland-dirt-patches_b00.png`, `look04_grassland-dirt-patches_b37.png`, `look05_grassland-dirt-patches_b37.png`, `look06_grassland-dirt-patches_b37.png` |
| Zone 1 ground | 1 | 2 | 490 | `look07_zone1_b13.png`, `look08_zone1_b80.png` |
| Grassland, sparse dirt | 2 | 2 | 484 | `look09_grassland-sparse-dirt_b01.png`, `look10_grassland-sparse-dirt_b53.png` |
| Grassland, rocky patches | 3 | 1 | 0 | `look86_grassland-rocky_b02_scripted.png` |
| Grassland, sparse dirt | 4 | 2 | 487 | `look11_grassland-sparse-dirt_b09.png`, `look12_grassland-sparse-dirt_b21.png` |
| Open water (lake surface) | 5 | 1 | 485 | `look13_open-water_b03.png` |
| Zone 6 ground | 6 | 3 | 506 | `look14_zone6_b07.png`, `look15_zone6_b19.png`, `look16_zone6_b95.png` |
| Zone 7 ground | 7 | 1 | 1 | `look17_zone7_b33.png` |
| Grassland, rocky patches | 8 | 5 | 487 | `look18_grassland-rocky_b15.png`, `look19_grassland-rocky_b15.png`, `look20_grassland-rocky_b15.png`, `look21_grassland-rocky_b18.png`, `look22_grassland-rocky_b73.png` |
| Grassland, water edge | 9 | 1 | 483 | `look23_grassland-water-edge_b04.png` |
| Dirt and boulders | 10 | 1 | 483 | `look24_dirt-boulders_b05.png` |
| Zone 11 ground | 11 | 3 | 485 | `look25_zone11_b14.png`, `look26_zone11_b14.png`, `look27_zone11_b14.png` |
| Zone 12 ground | 12 | 5 | 512 | `look28_zone12_b11.png`, `look29_zone12_b23.png`, `look30_zone12_b29.png`, `look31_zone12_b38.png`, `look32_zone12_b85.png` |
| Zone 13 ground | 13 | 1 | 484 | `look33_zone13_b08.png` |
| Grassland, rocky patches | 14 | 1 | 0 | `look87_grassland-rocky_b20_scripted.png` |
| Open water | 15 | 3 | 490 | `look34_open-water_b10.png`, `look35_open-water_b22.png`, `look36_open-water_b74.png` |
| Zone 16 ground | 16 | 1 | 1 | `look37_zone16_b17.png` |
| Zone 17 ground | 17 | 2 | 0 | `look88_zone17_b25_scripted.png`, `look108_zone17_b102_scripted.png` |
| Open water | 18 | 1 | 483 | `look38_open-water_b06.png` |
| Zone 19 ground | 19 | 1 | 484 | `look39_zone19_b26.png` |
| Zone 20 ground | 20 | 1 | 3 | `look40_zone20_b31.png` |
| Zone 21 ground | 21 | 5 | 18 | `look41_zone21_b30.png`, `look42_zone21_b52.png`, `look43_zone21_b66.png`, `look44_zone21_b79.png`, `look45_zone21_b83.png` |
| Grassland, rocky patches | 22 | 1 | 0 | `look89_grassland-rocky_b32_scripted.png` |
| Zone 23 ground | 23 | 1 | 7 | `look46_zone23_b35.png` |
| Zone 24 ground | 24 | 1 | 0 | `look90_zone24_b36_scripted.png` |
| Zone 25 ground | 25 | 3 | 17 | `look47_zone25_b41.png`, `look48_zone25_b43.png`, `look49_zone25_b100.png` |
| Grassland, plain | 26 | 5 | 10 | `look50_grassland-plain_b12.png`, `look51_grassland-plain_b27.png`, `look52_grassland-plain_b40.png`, `look53_grassland-plain_b46.png`, `look54_grassland-plain_b92.png` |
| Zone 27 ground | 27 | 1 | 0 | `look91_zone27_b42_scripted.png` |
| Zone 28 ground | 28 | 4 | 12 | `look55_zone28_b16.png`, `look56_zone28_b44.png`, `look57_zone28_b51.png`, `look58_zone28_b62.png` |
| Shore / beach edge | 29 | 1 | 1 | `look59_shore-edge_b45.png` |
| Shore / beach edge | 30 | 1 | 0 | `look92_shore-edge_b47_scripted.png` |
| Zone 31 ground | 31 | 1 | 0 | `look93_zone31_b48_scripted.png` |
| Zone 32 ground | 32 | 1 | 0 | `look94_zone32_b49_scripted.png` |
| Zone 33 ground | 33 | 2 | 5 | `look60_zone33_b50.png`, `look61_zone33_b61.png` |
| Zone 34 ground | 34 | 1 | 4 | `look62_zone34_b54.png` |
| Open water | 35 | 1 | 1 | `look63_open-water_b55.png` |
| Zone 36 ground | 36 | 1 | 0 | `look95_zone36_b56_scripted.png` |
| Zone 37 ground | 37 | 2 | 2 | `look64_zone37_b57.png`, `look65_zone37_b96.png` |
| Zone 38 ground | 38 | 1 | 1 | `look66_zone38_b58.png` |
| Zone 39 ground | 39 | 1 | 2 | `look67_zone39_b59.png` |
| Zone 40 ground | 40 | 1 | 0 | `look96_zone40_b60_scripted.png` |
| Zone 41 ground | 41 | 2 | 2 | `look68_zone41_b63.png`, `look69_zone41_b64.png` |
| Zone 42 ground | 42 | 1 | 1 | `look70_zone42_b65.png` |
| Zone 43 ground | 43 | 1 | 1 | `look71_zone43_b67.png` |
| Zone 44 ground | 44 | 2 | 4 | `look72_zone44_b39.png`, `look73_zone44_b68.png` |
| Dark grassland (olive) | 45 | 1 | 0 | `look97_dark-grassland_b75_scripted.png` |
| Zone 46 ground | 46 | 1 | 0 | `look98_zone46_b76_scripted.png` |
| Dark woven ground | 47 | 1 | 1 | `look74_dark-woven_b69.png` |
| Zone 48 ground | 48 | 1 | 1 | `look75_zone48_b70.png` |
| Zone 49 ground | 49 | 1 | 2 | `look76_zone49_b71.png` |
| Zone 50 ground | 50 | 1 | 1 | `look77_zone50_b77.png` |
| Zone 51 ground | 51 | 1 | 1 | `look78_zone51_b78.png` |
| Zone 52 ground | 52 | 1 | 1 | `look79_zone52_b97.png` |
| Zone 53 ground | 53 | 1 | 0 | `look99_zone53_b81_scripted.png` |
| Dark grassland (olive) | 54 | 2 | 6 | `look80_dark-grassland_b84.png`, `look81_dark-grassland_b99.png` |
| Grassland with stream | 55 | 1 | 0 | `look101_grassland-stream_b86_scripted.png` |
| Zone 56 ground | 56 | 1 | 4 | `look82_zone56_b72.png` |
| Sparse patch fragments | 57 | 1 | 0 | `look102_patch-fragments_b87_scripted.png` |
| Zone 58 ground | 58 | 1 | 0 | `look103_zone58_b88_scripted.png` |
| Sparse patch fragments | 59 | 1 | 0 | `look104_patch-fragments_b90_scripted.png` |
| Zone 60 ground | 60 | 1 | 0 | `look105_zone60_b91_scripted.png` |
| Zone 61 ground | 61 | 1 | 0 | `look107_zone61_b101_scripted.png` |
| Zone 63 ground | 63 | 1 | 0 | `look106_zone63_b93_scripted.png` |
| Grassland, plain | 64 | 3 | 4 | `look83_grassland-plain_b24.png`, `look84_grassland-plain_b28.png`, `look85_grassland-plain_b94.png` |
| Zone 65 ground | 65 | 1 | 0 | `look100_zone65_b82_scripted.png` |

Zone type 62 is the only descriptor-6 zone type no battle byte can
reach. Real battle windows mosaic neighbouring zone types around the
planted one; each render shows the uniform ground of its zone type.

---

# Field-family references (NOT battle looks — trace #7, kept for reference)

Descriptors 0–5, 7, 8 are field scene families — battles never use
them. Their renders (`desc<idx>_zone<zone>.png` in this folder) use
one representative map's real captured tiles (0, 1, 3) and the decoded
per-map palette; they show what each family's metatiles look like, but
a single map's scene does not load every tile its family uses
(tile-use coverage vs the capture: desc 0 = 87.4%, desc 1 = 64.3%,
desc 3 = 81.0%).

| # | Look | Representative PNG | Descriptor / zones | Where it appears |
|---|------|--------------------|--------------------|------------------|
| 13 | Overworld plain grass | desc0_zone19.png | 0 / 7 grounds | Overworld (MAP_ID 0 family) |
| 14 | Forest canopy | desc0_zone6.png | 0 / 6 grounds | Overworld |
| 15 | Shoreline | desc0_zone54.png | 0 / 6 grounds | Overworld |
| 16 | Open water | desc0_zone0.png | 0 / 3 grounds | Overworld |
| 17 | Town road / plank bridge | desc1_zone129.png | 1 / zones 129, 139 | Drogen (MAP_ID 1 family) |
| 18 | Patterned grass path | desc1_zone0.png | 1 / zones 0, 91, 115, 119 | Drogen family |
| 19 | Stone interior (room shell) | desc3_zone33.png | 3 / 20 grounds | Interior family (rep maps 5 / 446) |
| 20 | Inn room floor | desc3_zone70.png | 3 / zones 70, 71, 73 | Burning-inn interior (MAP_ID 446) |
| 21 | Brown scale-pattern floor | desc3_zone30.png | 3 / zones 30, 32 | Interior family |

Most desc-3 uniform builds are void-dominant (a room shell on empty
space) and render mostly black — that is the build, not a missing
tile: the inn capture covers the dominant tile in 162/165 desc-3
grounds. Desc-1's largest group renders as a town-tile mosaic for the
same reason (uniform build of town metatiles).

Descriptors **2, 4, 5, 7, 8** have no field renders: their palette
streams and caller-B tile chains are decoded (PAIRING.md), but every
scene loads most of its tiles through a per-scene DMA path that
traces #2–#7 did not identify, and no reachable rig capture exists
for their maps (rep maps 3, 13, 54, 102, 389 are past the early-game
area or behind the shrine gate). The remaining catalogue looks from
the Spriters Resource sheet (snow, desert sand, rocky cave tints,
carpet floors, wood planks, stone/tile dungeon floors, red-brick
lava floor, sky/clouds) belong to those unrendered families — as
FIELD scenes. Their BATTLE grounds are descriptor-6 layouts and are
covered by the trace #8 enumeration above wherever a battle byte
reaches them.
