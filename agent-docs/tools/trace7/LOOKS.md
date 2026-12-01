# True-colour terrain looks — trace #7 (2026-12-01)

Renders: `desc<idx>_zone<zone>.png` (240×160) in this folder — one per
distinct uniform-zone ground from the trace #6 census, for the
descriptors whose tile sets are pinned (0, 1, 3, 6). Method and proof
status per descriptor are in `PAIRING.md` (this folder) and trace #7 in
`tools/BATTLE_BUILDER_TRACE.md`.

## The set that matters for battles

Battles always use **descriptor 6** (proven, static + dynamic — see
PAIRING.md). Its 66 renders are the battle-terrain set. The byte-4
starting-area battle is proven pixel-exact: the assembled ROM-only
recipe renders the anchored zone-9 ground at **0 / 38,400 differing
pixels** vs a pristine rig capture (`_validation_desc6_zone9.png`).

| # | Look | Representative PNG | Descriptor / zones | Where it appears |
|---|------|--------------------|--------------------|------------------|
| 1 | Grassland, water edge | desc6_zone9.png | 6 / zone 9 | Starting-area overworld battles (battle byte 4) — the proven anchored battle |
| 2 | Grassland, dirt patches | desc6_zone0.png | 6 / 41 grounds | Starting-area overworld family |
| 3 | Grassland, rocky patches | desc6_zone3.png | 6 / zones 3, 8, 14, 22 | Overworld family |
| 4 | Open water (lake surface) | desc6_zone5.png | 6 / zones 5, 15, 18, 35 | Overworld family |
| 5 | Grassland, sparse dirt | desc6_zone2.png | 6 / zones 2, 4 | Overworld family |
| 6 | Grassland, plain | desc6_zone26.png | 6 / zones 26, 64 | Overworld family |
| 7 | Shore / beach edge | desc6_zone29.png | 6 / zones 29, 30 | Overworld family |
| 8 | Dark grassland (olive) | desc6_zone45.png | 6 / zones 45, 54 | Overworld family (dark-land side) |
| 9 | Dirt and boulders | desc6_zone10.png | 6 / zone 10 | Overworld family |
| 10 | Grassland with stream | desc6_zone55.png | 6 / zone 55 | Overworld family |
| 11 | Dark woven ground | desc6_zone47.png | 6 / zone 47 | Dark-land family |
| 12 | Sparse patch fragments | desc6_zone57.png, desc6_zone59.png | 6 / zones 57, 59 | Fragment metatile sets — small islands on backdrop, listed for completeness; not full grounds |

Dark-land battles reuse these layouts with the measured tint rule on
the palette (red unchanged, green −5, blue −6 — see
`agent-docs/BATTLE_TERRAINS.md`). 61 of 66 desc-6 grounds have their
dominant tile inside the byte-4 battle load set; the other 5 belong to
battle contexts (other battle bytes) whose load sets are not captured
yet.

## Field-family renders (reference, partial)

Descriptors 0–5, 7, 8 are field scene families — battles never use
them. Their renders use one representative map's real captured tiles
(0, 1, 3) and the decoded per-map palette; they show what each family's
metatiles look like, but a single map's scene does not load every tile
its family uses (tile-use coverage vs the capture: desc 0 = 87.4%,
desc 1 = 64.3%, desc 3 = 81.0%).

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

## Not rendered — and why the total is 21, not more

Descriptors **2, 4, 5, 7, 8** have no renders. Their palette streams
and caller-B tile chains are decoded (PAIRING.md), but every scene
loads most of its tiles through a per-scene DMA path that traces
#2–#7 did not identify, and no reachable rig capture exists for their
maps this session (rep maps 3, 13, 54, 102, 389 are past the
early-game area or behind the shrine gate). Rendering them with the
caller-B chain alone would cover only 4–10% of their grounds' tiles —
mostly-wrong pictures, so none were made.

The remaining catalogue looks from the Spriters Resource sheet (snow,
desert sand, rocky cave tints, carpet floors, wood planks, stone/tile
dungeon floors, red-brick lava floor, sky/clouds) belong to those
unrendered families. The count lands at 21 looks: 12 battle-proven
(descriptor 6) + 9 field-family references. Closing the gap needs the
DMA tile-load list per scene (a trace #8 candidate) or later-game save
files to capture those scenes on the rig.
