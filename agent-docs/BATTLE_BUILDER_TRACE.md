# Battle background builder — static trace (2026-11-30)

Code reading only; no game was run. Sources: Normmatt disassembly
(`bof-src/asm/`), the project's Improved USA ROM
(`roms/bof1_improved_usa.gba`, disassembled directly with
arm-none-eabi-objdump), and the recomp's generated C
(`~/rehearsals/battle1/BOF1R/LocalBuild/BOF1R_Recomp/generated/`).

## Read this first: two ROMs, two address layouts

- Normmatt's disassembly is of the **European (En, Fr, De)** ROM
  (`bof-src/README.md`: builds bof.gba sha1 `FDC7E7B6AB680229DCD159EB4DD7D1967B9E88EE`).
  Every address in the `.s` files is a **EU** address. EU and USA code is
  the same game logic, function for function, but **addresses do not carry
  over** (verified: EU battle functions at 0x080CE018/0x080CE608/0x080CE904
  do not exist at those addresses in the USA build — zero hits in the
  generated C and symbol map).
- All **USA** addresses below were read directly from the project's
  Improved USA ROM, so they match the game we actually ship.

## Headline finding

**The battle ground is not built by the battle code.** In the USA ROM,
*no* literal pool in the battle code region (file offsets ≥ 0xC0000, i.e.
the 0x080Cxxxx+ range that EU `battle.s` covers) references the VRAM BG2
tilemap (0x06000800), the tilemap staging buffer (0x02019FC0), or either
palette shadow (0x02020FC0 / 0x020211C0) — pointer scan over the whole ROM:
staging buffer has 36 pool users, palette shadows 78 + 69, **all** below
0xC0000. The two apparent 0x06000800 hits ≥ 0xC0000 (0x1A0CA5, 0x1E3185)
are unaligned data coincidences inside graphics data.

So the ground (tilemap + tiles + palette) is produced by the **engine /
scene-loading code in the 0x0800xxxx–0x080Bxxxx range (USA)** — the same
machinery that loads field scenes — and `battle.s` only handles combat,
actors, UI, sound, and register-shadow pokes. This matches the measured
behaviour (background follows the current area; the RAM hunt in
MAP_BUFFER_NOTES.md found no battle-side map buffer).

## Q1 — Which routine builds the BG2 ground tilemap, and from what?

**Not located as a single named routine — trail ends at the engine's
scene loader (see "where the trail stops").** What is established:

- EU `battle.s` contains **no** write to VRAM 0x06000800 / 0x06004000 and
  no DMA to palette RAM at all (grep over the whole file: the only DMA3
  setups are at lines 635, 711, 25379, 26405, 29165, 29198, all accounted
  for below). The only direct VRAM write in battle init is a *clear*:
  EU `sub_80CE608` (battle-init orchestrator, called by EU `sub_80CE904`)
  DMA-fills VRAM **0x06000F80** with 0x0000, 0x40 words (battle.s lines
  26325–26345, pools at 26405–26406: DMA3 = 0x040000D4, dest 0x06000F80,
  ctrl 0x81000040) — that is just the last 128 bytes (rows 30–31) of the
  BG2 tilemap being blanked.
- EU `sub_80CE018` (battle.s line 25327) DMA-fills the EWRAM staging
  tilemap buffer **0x02019FC0** with tile entry **0xF1FF**, 0x400 words
  (ctrl 0x81000400) — the same constant fill the RAM hunt saw live. But
  its only callers are in `magic.s` (lines 11175, 13384): it is a scratch
  clear for spell animations, **not** the ground builder.
- EU `sub_80CFED0` / `sub_80CFF14` (battle.s lines 29137/29170) are a
  DMA3 save/restore pair swapping 0x5B0 words between EWRAM 0x02004810
  and IWRAM 0x030025A0 — display-state save around sub-screens, not the
  ground.
- Battle UI tilemap drawing uses three blit helpers (EU `sub_80C1F0C`,
  `sub_80C1FC0`, `sub_80C2048`; battle.s lines 553/645/718) that address
  screens through a 2-entry descriptor table at EU **0x08216530**
  (`data/data1.s` line 30888: 0x10 bytes = 2 × {u32 base, u32 width}).
  These are used all over battle.s for menus/windows — UI only.
- The engine-side scene loader family (USA) includes a **byte-stream
  decoder at USA 0x08028D14**: it walks a data stream (cursor in r6,
  stream base in r9), reads u16 offsets from the stream, and issues
  CpuFastSet copies whose sizes are `(byte & 0x7F) << 3` words, with a
  flag test on byte bit 0x80 (objdump of ROM offsets 0x28D14–0x28E2A).
  It keeps the palette-table base (below) on its stack and reads fields
  of a caller-supplied record (e.g. `ldrb r2, [r4, #11]`,
  `ldrh r6, [r0]` via r5). *(Inferred: this is the map/scene data stream
  decoder — the same one that streams field maps — and the battle ground
  is one of the things it emits. Not proven for battles specifically.)*

## Q2 — What selects the palette block?

**Found (USA): the palette-bank loader and its table anchor.**

- USA **0x0802411C** is a one-bank palette loader (objdump, ROM offsets
  0x2411C–0x2414A; pools at 0x2414C/0x24150/0x24154 read from the ROM):
  - `CpuFastSet` (BIOS SWI 0x0C, stub at USA 0x080A0210) copies **8 words
    = 32 bytes = one 16-colour bank** from `0x081A0E7C + arg0` (ROM) to
    `0x02020FC0 + arg1` (EWRAM palette shadow A), then a second
    CpuFastSet mirrors shadow A → `0x020211C0 + arg1` (shadow B).
  - Both args are **raw byte offsets** (zero-extended from 16 bits), not
    indices — the caller does all the arithmetic.
  - The two shadows are exactly 0x200 apart (0x02020FC0, 0x020211C0):
    two full 512-byte palette copies. *(Inferred: current palette +
    fade/backup copy — the engine's fade system works on these.)*
- The anchor **0x081A0E7C** is the palette region the engine actually
  references: dozens of literal pools across engine code hold it (ROM
  offsets 0x2414C, 0x28D60, 0x28FFC, 0x292E0, 0x2B620, 0x2B7A0, 0x3334C,
  0x3AF90, 0x3B010, 0x6D138, 0x755CC, …). Note this is **0x200 past** the
  previously measured table start: the grassland scene palette at
  0x081A1E7C is **anchor + 0x1000** (8 blocks of 512 B from the anchor;
  block 9 counting from 0x1A0C7C). A scene's bank *n* is loaded by
  calling the loader with `arg0 = sceneOffset + n*0x20`,
  `arg1 = n*0x20` *(inferred from the loader's shape; the per-scene
  caller was not isolated)*.
- **No pointer to 0x081A0C7C, 0x081A1E7C, or the table base exists
  anywhere in the USA ROM** (full-ROM word scan) — consistent with
  everything going through the 0x081A0E7C anchor + computed offsets.
- The loader has **no direct BL callers** in the ROM (BL scan) — it is
  reached through a function pointer / dispatch table *(inferred)*.
- EU side, the battle-init orchestrator EU `sub_80CE608` reads a byte at
  IWRAM **0x03006B10** (EU) and maps it to values 0x13–0x16 passed to EU
  `sub_8006AC8` (special cases: byte 0x00, 0x2F, 0x31, 0x33; battle.s
  lines 26105–26325). EU `sub_80C4B50` reads the ROM area/encounter table
  at EU **0x08397280** at `[byte + 0x3FF]` and at computed offsets, using
  the same 0x03006B10 byte. *(Inferred: that byte is the current
  map/area id the encounter system works from — the same key the scene
  loader uses to pick the scene record, hence its palette/tiles. The
  0x13–0x16 values look like music/scene commands, not the palette index
  itself.)* The USA IWRAM layout differs (no 0x03006B10 pointer exists in
  the USA ROM), so do not lift the EU RAM address into USA work.

## Q3 — Tileset selection and the decorative patch roll

**Not found.** Established negatives:

- No pointer to the grassland tile start 0x0815E33C exists anywhere in
  the USA ROM (full-ROM word scan), and no pointer into the surrounding
  field-tileset region from code — the tileset is reached by computed
  offset/record field, like the palette. The stream decoder at USA
  0x08028D14 (Q1) is the kind of code that would emit the tile graphics
  (it CpuFastSets stream-described chunks), but the battle-specific path
  was not isolated.
- The game's small RNG **was** located (EU `sub_8002830`, sub_8002524.s
  line 401): a 4-byte state at IWRAM **0x03000800** with an index byte at
  0x03000804 cycling 0–3; each call bumps the index, folds +0x13 into the
  selected state byte, and returns a byte. It is called all over battle
  code (damage, AI). **Whether the patch roll uses it is unproven** —
  no caller was traced to a tilemap-writing loop, because no
  tilemap-writing loop was found in battle code at all (see headline).

## Q4 — Where is the tint (green −5, blue −6) applied?

**Not found.** Established negatives:

- There is **no** 0x7C00/0x03E0-mask colour math anywhere in the EU
  disassembly (grep over all of `asm/`), and the USA palette-bank loader
  (0x0802411C) copies banks **verbatim** — no arithmetic on the colours.
- The tint is therefore *not* in the bank loader and *not* in any
  mask-based routine in the disassembly. Remaining candidates, in order:
  (a) an engine palette pass over shadow A/B that extracts channels with
  shifts instead of masks (the shift+mask sweep found ~80 candidate
  functions game-wide — too many to clear by hand here); (b) the fade
  engine producing the dark variant as a "faded" copy in shadow B
  (shadow B's 69 pool users were not audited). *(Both inferred
  candidates, unverified.)*

## Where the trail stops / next steps

1. The battle-side handoff into the engine scene loader was not pinned:
   the battle state machine (EU `sub_80CEF94`, which calls the init
   orchestrators EU `sub_80CE904`/`sub_80CE8DC`) passes a scene/map key
   (the 0x03006B10 byte, EU) to encounter code, but the exact call that
   makes the engine load the battle scene's graphics was not isolated.
   Next step: trace callers of USA 0x08028D14 (stream decoder) and of
   the functions whose pools hold 0x081A0E7C at ROM offsets 0x28D60 /
   0x292E0, and find which one runs at battle start with the area key.
2. To find the patch roll: find who writes tile entries into the battle
   BG2 map *in the engine* — search engine functions that loop over a
   32-wide grid and call EU `sub_8002830` (RNG) — now a small search
   because it can be restricted to callers of the stream decoder's
   output stage.
3. For the tint: audit writers of palette shadow B (USA 0x020211C0)
   other than the bank loader's verbatim mirror copy.

## Ruled out (do not re-check)

- A dedicated battle-background table/routine inside `battle.s` — the
  file's only DMA/VRAM/palette activity is fully accounted for above.
- Direct pointers to the palette table base, the grassland palette
  block, or the grassland tiles anywhere in the USA ROM — none exist;
  all access is anchor (0x081A0E7C) + computed byte offset.
- The 0x02019FC0 staging-buffer clear (EU `sub_80CE018`) as the builder —
  it is a magic-animation scratch clear.
- Mask-based (0x7C00) tint code anywhere in the EU disassembly.

---

# Trace #2 (2026-11-30, later session) — the scene-load family, decoded

Static analysis only, USA ROM, arm-none-eabi-objdump (Thumb) + two
helper scanners (`tools/trace2/scan_calls.py` — Thumb BL + literal-pool
scan; `tools/trace2/decode_streams.py` — stream walker). Two claims from
trace #1 are **corrected** here:

- **0x08028D14 is a palette chunk loader, not the tile/tilemap
  emitter.** Tiles go through a separate loader (0x08028B94, below).
- **The bank loader 0x0802411C does have direct Thumb BL callers** —
  19 of them (0x0801E8AE, 0x0801EA12, 0x0801F304, 0x0801F3DA,
  0x0801F3E4, 0x0801F3EE, 0x0801F6A8, 0x0801F716, 0x0801F720,
  0x0801F7EA, 0x0801F8F4, 0x0801F9D8, 0x0801FABA, 0x0801FB9E,
  0x0801FBA8, 0x0802004C, 0x08024D18, 0x080260B8, 0x08026190).
  *(Scan result; individual sites not all disassembled. Trace #1's
  "no BL callers / dispatch only" was wrong.)*

## The global scene record

All scene loading works on one global record in IWRAM:

- Base **0x030023E0**; graphics sub-record at base+0xA0 =
  **0x03002480**; **MAP_ID (u16) at base+0xA4 = 0x03002484** (matches
  the rig-measured MAP_ID address).
- For this record, the palette decoder's index field (sub-record +4)
  **is** MAP_ID, and its alternate index field (sub-record byte +0xB,
  RAM 0x0300248B) is a per-scene byte whose ROM source was not traced
  (see "still missing").

## Q1 — Who calls the decoder 0x08028D14, and with what?

The decoder has exactly **6 Thumb BL call sites**: 0x08010BE2,
0x080285FA, 0x080287C2, 0x0802921A, 0x0804AE7E, 0x0804AF52. The middle
three are the scene-load family (fully read); 0x08010BE2 and
0x0804AE7E/0x0804AF52 were **not** examined.

**Decoder contract** (objdump 0x28D14–0x28E34): args r0 = sub-record
pointer, r1 = destination byte offset in palette shadow A, r2 = u16
offset-table base, r3 = stream base. It walks (cmd byte, u16
src_offset) triples: CpuFastSet copies `(cmd & 0x7F) << 3` words =
`(cmd & 0x7F) × 32` bytes from **srcbase + src_offset** to shadow A +
r1 + accumulated; bit 0x80 of cmd = continue. srcbase is read from a
stack slot indexed by the byte at IWRAM **0x0300169C** whose entry 0
is the palette anchor **0x081A0E7C** (pool at ROM 0x28D60); entries ≥ 1
would read uninitialized stack, so the byte is effectively 0 in all
traced flows *(inferred)*. After the walk it mirrors the loaded 256
bytes shadow A → shadow B at offset r1 and zeroes colour 0 (first
2 bytes) of both shadows.

Initial cursor selection inside the decoder:
- r1 ≥ 0x180 → cursor = u16 at [r2 + sub-record u16 @+4 × 2]
  (for the global record: [table + MAP_ID × 2]).
- r1 < 0x180 and flag byte at IWRAM **0x030040EC** ≠ 0 → cursor =
  u16 at [r2 + sub-record byte @+11 × 2]; plus a side copy
  ROM[0x080F9760 + sub-record[11]] → EWRAM 0x0202B7AF.
- r1 < 0x180 and flag == 0 → cursor from helper **0x08028E34**
  (below).

**0x08028E34 (cursor resolver):** default cursor = table[sub-record
u16 @+4] (= table[MAP_ID] for the global record). If byte 0x0300169C
≠ 0 it returns the default at once. Otherwise it applies
event-dependent overrides from an 11-entry × 6-byte table at ROM
**0x080AE262** ({u16 map_id, u16 zone, u16 alt_index}): an entry
matches when its map_id == MAP_ID and its zone == the byte at
0x030045B1 (zone byte, below); a set event flag (helper 0x08001770)
then swaps the cursor to table[alt_index]. Special case
sub-record+4 == 212 (0xD4) consults a byte at EWRAM 0x0202DE82;
fallback table entry 0x1F3.

**Caller A = 0x080285CC** (record = arg0). Sets [0x03004190] =
0x02005810, flag byte [0x030040EC] = 1, strh [0x03001670] = 0. Calls:
decoder(record+0xA0, **dest 0x60 = bank 3**, table **0x0819FEA0**,
stream **0x081A0A40**); tile loader 0x08028B94(index = byte at
record+0xAB, table1 0x0819F9E4, stream2 0x0819F3A8); helpers
0x08028980 / 0x08028A20 (scene-object initializers — they read MAP_ID
and per-map flag tables at ROM 0x080F0295/0x080F04C4/0x080F0548/
0x080F0595). Only caller: **0x08073572**, inside function
0x08073544, which also sets the flag byte, calls 0x080284C0 (scene
init), 0x0806CE1C, 0x08072FEC, copies a byte from ROM table
0x08150B3F + [0x0300485E] to EWRAM 0x0202B7AF, then calls A with
record = **0x030023E0** (the global base).

**Caller B = 0x08028770** (record = arg0). Builds (table, stream)
pairs from a ROM pointer table at **0x080A62D8** holding exactly 2
pairs: pair0 = {table 0x0819FAB4, stream 0x0819FF6C}, pair1 = {table
0x0819F604, stream 0x0819E1B4} (the following words 0x00B20180 /
0x00110000 are not pointers). Pair chosen by byte 0x0300169C.
Dest offset r1 = **0x20 (bank 1)** if flag byte 0x030040EC == 0, else
**0x60 (bank 3)**. Before the decoder it calls **0x08023F5C**
(player pixel x = ldrh [0x03002AB0+2], y = ldrh [0x03002AB0+6]) and
stores the returned byte at **0x030045B1** (zone byte, below). Then
decoder(record+0xA0, r1, pair); tile loader 0x08028B94(index =
MAP_ID, pair selected from the same table); 0x08028980; 0x08028A20.
Callers of B: **0x080019E8, 0x0800278A, 0x08067982**.

**Caller C = 0x080291F4** (arg = map id u16). entry = u16 table at
**0x0821E038**[map_id]; if 0xFFFF, skip; else decoder(record =
0x03002480, **dest 0x180 = banks 12–15**, table 0x0821E038, stream
**0x0821E418**), then 0x08029008(ldrh [record+4]). Callers:
**0x08002790** and **0x08003586** (thin wrapper at 0x08003580).

**Orchestrators:** 0x08002728 (reached via wrapper 0x08002820)
runs, in order: [0x03004190] = 0x02005810; byte [0x030043F8] =
(0x08037754(MAP_ID) != 0xFF); 0x080284C0(base); a DMA setup toward
VRAM 0x06000000; **0x08028770(base)**; **0x080291F4(MAP_ID)**;
0x0802B7B0; 0x08069088; 0x0803A80C; 0x080591F8; 0x0803D454(MAP_ID)
unless [base+0xA0] == 4; more scene work. A sibling orchestrator at
**0x08001970** calls 0x080284C0(base) + 0x08028770(base) +
0x08033024/0x08003580/0x08001B08/0x0803D454. The 0x08067982 call
site wraps B in a save/restore of 0x50-byte structs around
0x080284C0 — consistent with the battle-exit scene-reload path
*(inferred)*.

**Answer to "is it called during battle setup?": No.** None of the
decoder's callers, and none of callers A/B/C, sits in battle code;
all are scene-load paths (field scene entry / transitions / the
event function 0x08073544 / a save-refresh path). The battle reuses
the scene loaded when the area was entered — which is exactly why
the RAM hunt's only large EWRAM rewrites were the battle-**exit**
reload (the orchestrator re-running), and why the background follows
the area you are standing in.

## Tile-graphics loader = 0x08028B94

Args: r0 = index, r1 = table1 (u16 offsets), r2 = stream2 base.
offset = u16 [table1 + index×2]; triple at [stream2 + offset] =
{u16 subindex, u8 byte2}; 6-byte record at **0x0819D980** +
subindex×6 = {u24 src_ofs, u8 byte3/flags, u16 size}. If byte3 ≠ 0
and 0x08037754(index) ≠ 0xFF: size <<= 1 and a copy via 0x080377A8
happens first. Helper **0x08029268**(0x0815327C + src_ofs, …)
returns the actual source pointer (a decompressor/expander; sets a
flag byte when it transforms data). Finally DMA3 is programmed
(registers at 0x040000D4) from that pointer to **VRAM 0x06004000 +
((byte2 & 0x7F) << (8 + flag))** with count 0x80000000 |
(size >> 1). Data base **0x0815327C** (pool at ROM 0x28C68);
records table **0x0819D980** (pool at ROM 0x28C64).

## Verified decodes (stream walker + record reader, this session)

- **Caller A, index 0:** one chunk — 96 bytes from **anchor +
  0x1000** → banks 3, 4, 5. This *is* the grassland scene palette
  block (ROM 0x081A1E7C), so trace #1's "grassland = anchor +
  0x1000" is now explained mechanically, and the starting scene's
  sub-record byte +0xB is 0 *(the index that produces it; the byte's
  own origin is untraced)*.
- Caller A, indices 1/3: 96 bytes from anchor + 0x1060 → banks 3–5;
  indices 4/5: bank-level remixes of anchor + 0x1060 / +0x10C0 /
  +0x1100 / +0x10A0 → banks 3–5. Scene variants are assembled at
  **bank granularity** from the block region.
- Caller B pair0, MAP_ID 0 (overworld): 192 bytes from anchor +
  0x0000 → banks 1–6 (base block; caller A's banks 3–5 land on top
  when A runs).
- Caller C, MAP_ID 0: banks 12–15 assembled from 4 scattered banks
  (anchor + 0x4F00, +0x5120, +0x4720, +0x59A0).
- **Tiles, caller A index 0:** record → src_ofs 0xB0C0 → ROM
  **0x0815E33C** — the exact address the earlier byte search found
  the grassland battle tiles at — size 0x9E0 (79 tiles), byte2 0x30
  → VRAM 0x06007000. Caller B pair0 index 0: 0x400 bytes from ROM
  0x0815403C → VRAM 0x06004000.

## Q2 — What computes the palette offset at battle start?

Nothing at battle start (see Q1). At **scene load**, selection is
entirely table/stream-driven:

- Banks 1–6 base: caller B's stream, index = MAP_ID (via
  0x08028E34's default), pair by byte 0x0300169C.
- Banks 3–5 scene overlay: caller A's stream, index = scene
  sub-record byte +0xB.
- Banks 12–15: caller C's stream, index = MAP_ID.
- The "grassland value" is caller A index 0 → the single chunk from
  anchor + 0x1000.

**Zone byte (new):** 0x08023F5C(x, y) returns the byte at EWRAM
**0x0202B1C0** + ((y>>8)<<5) + ((x>>8)&0x1F) — a 32-wide grid of
zone ids over the map in 256-px cells. Caller B refreshes the
current zone byte at 0x030045B1 on every scene load. A watcher at
**0x080240BC** recomputes it from the camera position; when it
changes, the new variant byte v = ROM table **0x081A7A7C**[zone]
(right after the 55 palette blocks) is stored at 0x030045B2 and
**0x08028F48(v)** runs: for group 0..3 it reloads **palette banks
4–7** in *both* shadows from anchor + (byte at
[0x081A7A7C + 0x100 + (v&3)×64 + group] << 5). Banks 4 (water) and
5 (rocky) are exactly the banks that differed between the bright
and dark battles measured earlier — zone-driven bank swaps are
part of that difference *(the bank-3 part is Q3, still open)*.

## Q3 — Tint audit (green −5, blue −6)

Writers/readers of the shadows, categorized from the literal-pool
scan (78 A-pools / 69 B-pools from trace #1, re-examined):

- The decoder's A→B mirror (0x08028D14 tail) and the bank loader's
  A→B mirror (0x0802411C): verbatim.
- 0x08028F48 (above): writes banks 4–7 of **both** shadows, verbatim
  from ROM.
- A palette-effects library at **0x08002C00–0x08005400**: ~12
  functions reference both shadows in adjacent pool pairs (pools at
  ROM 0x2C74/0x2CBC, 0x3260/0x32A4, 0x39D4/0x3A1C, 0x3C94/0x3C9C,
  0x3E10/0x3E14, 0x44B8/0x44BC, 0x4588/0x458C, 0x4698/0x46A0,
  0x47C8/0x47D0, 0x48E0/0x48E8, 0x49AC/0x49B4, 0x4BC4/0x4BCC,
  0x52AC/0x52B8, 0x531C/0x5324). One member was read in full:
  **0x08002E44** steps two packed counters (IWRAM 0x03000806,
  0x03003FAC) by (+0x300, +0x200) or (−0x300, −0x200) per call —
  an asymmetric (3:2) fade stepper — and writes derived byte pairs
  to 0x03001624 / 0x030016AC. The function before 0x08002CCC
  programs DMA3 to commit shadow A **or** B (selected by a byte at
  0x030043DC) to palette RAM 0x05000100 (OBJ palette), 0x40 words.
- **No function read in either trace performs a per-channel
  constant subtraction on shadow colours.** Combined with trace
  #1's negative (no 0x7C00-mask math in the disassembly) and with
  everything else in this system being table/stream-driven, the
  dark bank-3 variant is **most likely data-assembled** (a stream
  index selecting different anchor chunks) rather than computed
  *(inferred)* — but the exact dark bank-3 source was **not**
  pinned: its 32-byte sequence is not in the ROM (earlier search),
  and no arithmetic producer was found. Still-open candidates: the
  three unexamined decoder callers (0x08010BE2, 0x0804AE7E,
  0x0804AF52) and the unread members of the palette-effects
  library.

## Q4 — Offline-render recipe: what a capture tool should read

For a scene identified by (MAP_ID, sub-record byte +0xB, zone
byte), all from the USA ROM:

1. **Palette banks 1–6:** walk caller B's stream — pair table at
   0x080A62D8 (pair by byte 0x0300169C; pair0 = table 0x0819FAB4 /
   stream 0x0819FF6C), cursor = table[MAP_ID] (subject to
   0x08028E34's event overrides), chunks copy from anchor
   0x081A0E7C + src_offset into banks starting at 1.
2. **Palette banks 3–5 (scene overlay):** walk caller A's stream
   (table 0x0819FEA0 / stream 0x081A0A40), cursor =
   table[sub-record byte +0xB], chunks into banks starting at 3.
3. **Palette banks 12–15:** walk caller C's stream (table
   0x0821E038 / stream 0x0821E418), cursor = table[MAP_ID], chunks
   into banks starting at 12.
4. **Palette banks 4–7 (zone variant):** v = byte table
   0x081A7A7C[zone]; bank source for group g = anchor +
   (byte at [0x081A7A7C + 0x100 + (v&3)×64 + g] << 5).
5. **Tiles:** for each loader call (caller A: table1 0x0819F9E4 /
   stream2 0x0819F3A8, index = sub-record byte +0xB; caller B: the
   pair's table/stream, index = MAP_ID): triple → 6-byte record at
   0x0819D980 + subindex×6 → tile data at 0x0815327C + src_ofs
   (via the 0x08029268 expander when byte3 ≠ 0), DMA'd to VRAM
   0x06004000 + ((byte2 & 0x7F) << (8 + flag)).

**Still missing for a full offline render:**
1. **The tilemap/layout builder.** None of the traced loaders
   writes a tilemap — they move palettes and tile graphics only.
   Who emits the ground layout (and the decorative patch roll)
   is still unknown; the scene loader's EWRAM outputs measured in
   the RAM hunt (incl. 0x02019FC0..0x0201A7C0 and
   0x0201AFC0..0x0201BFC0) are the remaining candidates.
2. **The ROM source of the scene sub-record byte +0xB**
   (caller A's index) — set into the scene record from map data
   by a loader not traced here.
3. **The dark bank-3 source** (Q3).
4. Caller B's tile-pair selection reads pairs at
   [0x080A62D8 + (byte 0x0300169C + MAP_ID) × 8] as the code was
   read — only 2 pairs exist, so how MAP_ID ≥ 2 scenes pick a
   pair needs runtime confirmation.
5. Writers of the variant byte 0x0300169C were not traced
   (pool refs at ROM 0x28890, 0x28C78, 0x28C98, 0x28D0C, 0x28D64,
   0x28E84 are all reads in the traced family).

---

# Trace #3 — 2026-11-30 (evening): the tilemap/layout builder FOUND (battle ground)

Method: static disassembly (USA ROM, arm-none-eabi-objdump) + TCP-rig
confirmation. Rig tools in tools/trace3/ (dis.py, findldr.py,
findbl.py, pool2func.py, snap_cycle.py, trace_writers.py, wp_drive.py;
snapshots in trace3/snaps/). Two framework features did the heavy
lifting: the runtime trace ring (GBARECOMP_RUNTIME_TRACE=1, TCP
`runtime_trace`) and the mem-write watchpoint
(GBARECOMP_ABORT_ON_MEM_WRITE_ADDR + GBARECOMP_TRACE_DUMP_DEPTH).

## Corrections to traces #1/#2

- Trace #1's "no pool in the battle code region references the
  tilemap staging buffer" was WRONG. The staging quarters have ~50
  pool references ROM-wide, including a battle-region cluster
  (Q1 pools at ROM 0x80650B4/0x80651AC/0x806520C/0x8065260/0x80652BC;
  Q2 pools at 0x8063850/0x80640E8; the builder family below).
- Trace #2's "battles reuse the scene loaded at area entry" holds
  for PALETTES and TILE GRAPHICS, but NOT for the ground LAYOUT:
  the layout is built at BATTLE ENTRY (measured, below). That is
  consistent with trace #2 finding no layout work in the palette/
  tile loaders — the layout builder is separate battle-setup code.

## The staging area, precisely

EWRAM 0x02019FC0..0x0201BFC0 is 0x2000 bytes = four 32x32 u16
quarters: Q0 0x02019FC0, Q1 0x0201A7C0, Q2 0x0201AFC0, Q3
0x0201B7C0 (a 64x32-cell BG workspace). A dirty-block uploader
(function ending bx lr at 0x0800087C; flags word at IWRAM
0x03001694) DMAs one quarter per flag bit: bit16 Q0->VRAM
0x06000000, bit17 Q1->0x06000800, bit18 Q2->0x06001000, bit19
Q3->0x06001800 (DMA3, 0x400 halfwords each), then clears the bit.
Right after it (~0x080008B8) a helper DMAs 0x020127A0 -> 0x02011DA0
(0x500 halfwords), explaining that reload-signature pair (a 2,560 B
block and its shadow; purpose not pinned).

Measured on the rig (snap_cycle.py, field-spot state, two battles):
- Field -> battle entry: Q0/Q1 UNCHANGED; Q2 changes 202 cells,
  Q3 changes 154 cells. The battle ground lives in Q2+Q3.
- Battle exit: staging restored byte-exact (field vs after-exit
  diff = 0 in all four quarters) — the exit reload rebuilds the
  field scene.
- Battle 1 vs battle 2 settled (same spot, consecutive): ground
  rows IDENTICAL; only 4 cells differ, at Q2 idx 588/589/619/620
  (rows 18-19) — the 0xC0xx-palette strip under the arena, i.e.
  the enemy-side strip, not the ground. The large per-battle
  ground differences measured earlier (~197/600 cells) must come
  from the bright/dark VARIANT (palette bits are packed into the
  layout entries, so a variant flip changes many u16 values),
  not from a per-fight patch re-roll at this spot. Whether any
  RNG-driven patch roll exists on top is NOT proven either way.

## The builder (battle ground)

Watchpoint proof: GBARECOMP_ABORT_ON_MEM_WRITE_ADDR=0x0201B1D8
(a Q2 arena-interior cell) tripped during the battle-entry
transition at **PC 0x0806B83A**, value 0x804F, with the trace dump
showing a row-writing loop reading a ROM stream (pointer in
r3/r4 advancing through 0x08150CCC..0x08150CF0). CPU watchpoints
on Q1 (0x0201A400) and on VRAM 0x06000C00 never tripped in a full
battle cycle — those paths are DMA-filled (DMA/CpuFastSet bulk
writes do not emit per-word trace events; lesson recorded).

The builder is a FAMILY of row-band writers in the battle-setup
region, called from the battle scene setup code around
0x08071Fxx-0x080720xx (the same family as 0x08073544, palette
caller A's only caller — so palette-scene load and layout build
are siblings under one battle/scene setup tree):

- **0x0806B710** (only BL caller: 0x08072056). Args: r0 = palette
  selector (becomes entry bits 12-15 via <<12), r1 = column
  offset, r2 = first row. Three phases:
  1. DMA strip phase: for 10 rows starting at r2, writes a DMA3
     descriptor directly to the DMA regs (0x040000D4): SAD =
     u16 strip table at **0x08150C78** indexed by
     ((row mod 6) - (first-row mod 6)) mod 6 (entries are the
     tile entries 0x8041..0x8046 repeating), DAD = desc.destB +
     desc.widthB*row*2 + col*2, CNT = 0x8000000A (10 halfwords).
     Then calls 0x080739D0(1) per row.
  2+3. Delta-stream row phases (store sites 0x0806B7FA and
     0x0806B83A; a sibling loop at 0x0806B7AC belongs to the same
     function): for each row, dest = desc.destA +
     desc.widthA*row*2 + col*2; stream = a 0-terminated u16
     sequence; each entry written = 0x8000 | (r0<<12) | 0x40 +
     delta. Streams are consecutive segments starting at
     **0x08150CC0**, 0x08150CD6, 0x08150CEC, ... The delta packs
     the tile offset (tile = 0x40 + (delta & 0xFF)-ish; observed
     deltas 0x0007..0x0015) and flip/palette bits (0x400/0x800
     observed: delta 0x407 -> entry 0x8447, 0x40C -> 0x844C).
     Calls 0x080739D0(0) after each row.
- **0x0806BA58** (called at 0x08071FEA with r0=0, r1=7, r2=1):
  sibling writer; its inner writer (store PC 0x0806BAF0, lr
  0x0806BAB9) takes (dest, stream, header) args — observed
  writing Q2 row 2 from stream 0x08150D18 with the same
  base+delta scheme.
- **0x0806CB08**: called right after 0x0806BA58 in the same setup
  routine; not read in detail.
- **0x080739D0**: called by the builders with r0=0/1 after rows;
  writes 3 to IWRAM 0x030010F0 when called with r0=0 (from the
  trace). Role not pinned (task/frame helper inferred). NOT
  shown to be the game RNG.

## The layout data block (ROM 0x08150C68)

The ONLY descriptor of its form in the ROM (verified by scan):
- +0x00 u32 destA = 0x0201AFC0 (Q2)
- +0x04 u32 widthA = 32
- +0x08 u32 destB = 0x0201B7C0 (Q3)
- +0x0C u32 widthB = 32
- +0x10 strip table (0x08150C78): u16 tile entries 0x8041..0x8046
  repeating (6-phase strip used by the DMA phase)
- +0x58 (0x08150CC0): the delta streams, back-to-back
  0-terminated u16 row segments; the block runs >2 KB without a
  long zero run (dense streams). The neighbourhood also holds
  other stream-like data (0x05BF/0x56B5/0x03E0 runs just before
  the header) and, at 0x08150B30, an ASCII leftover
  "BATTLE_DEBUG=0" followed by byte tables (incl. the
  0x08150B3F table from trace #2).

~52 pool slots across 0x0806B5DC..0x080737D4 hold the literal
0x08150C68 — the whole battle-setup family works on this one
descriptor. INFERRED: per-terrain variety comes from (a) which
builder calls/args the setup routine makes (row bands, column
offsets, palette selector r0) and (b) the tileset+palette loaded
at area entry — NOT from multiple layout descriptors. How the
setup routine chooses (MAP_ID? zone byte? a battle-type byte?)
was NOT pinned this session.

## Q2 (patch roll) — status

The roll, insofar as it exists at the sampled spot, is decided
at battle entry by the setup routine's choice of builder calls
(the ground is written then, never at scene load). Two
consecutive battles at the field spot produced identical ground
rows; the bright/dark difference is a variant choice that
changes packed palette bits across the layout. The exact
selector and any RNG involvement remain unpinned; 0x080739D0 is
not proven to be the RNG (RNG state at 0x03000800 was not
observed in the builder's register contexts).

## Q3 (scene record byte +0xB) — still unpinned, narrowed

Ruled out as writers: 0x08028AD8 (writes sub-record +0, +2,
+0x10 only — from the per-map flag byte at ROM 0x080F92D4[MAP_ID]:
bits 0-2 -> u16 [+0], byte>>4 -> u16 [+2], bit 3 -> byte [+0x10])
and 0x08028B30 (writes descriptor fields at record +0x6C..+0x7E;
its index = 0x080F92D4[MAP_ID]>>4, or 6 when flag 0x030040EC is
set; descriptors = 16-byte {ptrA,ptrB,ptrC,ptrD} records at ROM
0x080F9244 — ptrC block is exactly 0x2000 B and ptrD block
0x400 B in every entry read; the consumer of +0x6C..+0x7E was
not traced). The +0xB byte's writer is still unknown; it is
most likely set when the scene record is first populated at
area entry (the record's other initializers were not fully
enumerated).

Also found while hunting: 0x08028400 expands descriptor ptrA —
a BIT-PACKED stream (1 bit/cell) — into a byte-per-cell grid at
EWRAM [0x03004190] = 0x02005810 (inside the 0x02005A0C..0x02006291
reload range), setting bit (4 << mode) per set bit, mode = byte
at 0x03004170. This is an attribute/collision-style layer of the
field scene system, not the visual tilemap.

## Q4 (dark bank 3) — the 3 named callers ruled out

All three unexamined decoder callers are ordinary caller-B-family
palette loads: record = sub-record 0x03002480, dest r1 = 0x20
(bank 1), table 0x0819FAB4, stream 0x0819FF6C (caller B's pair0):
- 0x08010BE2: small function, guarded by a byte != 1 check.
- 0x0804AE7E / 0x0804AF52: twin scene-load entry points
  (0x0804AE6C / 0x0804AF3C) — set u16 [0x03001864] = 7, call the
  decoder, then 0x0803D454(MAP_ID) and 0x080017EC(0x24).
None assembles or transforms bank 3. Combined with traces #1/#2
(no per-channel subtract in any shadow writer read), the dark
bank-3 source remains unpinned; the standing inference
(data-assembled via a caller-A stream index picking different
anchor chunks) is unchanged. The palette-effects library members
(0x08002C00-0x08005400) were only partially read (trace #2 read
0x08002E44 in full); they remain the only unexamined candidate
area named so far.

## Still missing after trace #3

1. The FIELD (Q0/Q1) visual tilemap writer — the battle ground
   builder is found, but which routine writes the field BG
   tilemaps into Q0/Q1 at area entry was not pinned (the
   0x08028400 bit-grid expander is an attribute layer, not it).
2. The battle setup routine's selection logic: which builder
   calls/args per terrain/variant, and what input drives it
   (MAP_ID / zone / battle type / RNG).
3. Q3: writer of scene record byte +0xB.
4. Q4: dark bank-3 source (all named candidates now ruled out
   except the partially-read palette-effects library).
5. Full decode of the delta-stream block (row segmentation,
   how many distinct stream sets / terrains it holds) — the
   format is understood well enough to write a decoder, but the
   block's extent and indexing are not mapped.

---

# Trace #4 — the offline decoder/renderer, built and proven (2026-11-30, late evening)

Tools: `tools/decode_layout.py` (staging decoder) and
`tools/render_ground.py` (BG-stack renderer). Ground truth: the
trace3 snaps (field.bin -> battle1_entry.bin; battle1's staging is
identical at entry and settled). The rig reproduced battle1 exactly
once more this session (Q2/Q3 0 cells differ from the snap), and the
entryproof dumps (VRAM/palette/IO/screenshot of that same battle)
live in `tools/trace3/entryproof/`.

## What the battle picture actually is (corrects the trace #3 framing)

The staging quarters are NOT the ground texture. In battle the four
BGs are (IO captured live): BG0 cnt 0x024C map VRAM 0x1000 (= Q2),
charbase 0xC000, scroll (0,16), priority 0; BG1 cnt 0x034D map VRAM
0x1800 (= Q3), charbase 0xC000, scroll (0,0), priority 1; BG2 cnt
0x0146 map VRAM 0x0800, charbase 0x4000, scroll (264,0), priority 2;
BG3 cnt 0x0047 map VRAM 0x0000, charbase 0x4000, priority 3. Q2/Q3
hold the battle UI (window fills, text, HP boxes) plus ground decals;
the visible ground texture is BG2's map, which is built by the scene
loader (not the battle setup), is NOT held in any staging quarter or
anywhere in EWRAM (full-dump search negative), and is byte-identical
across four independent captures of this scene (cand0/1/2 +
entryproof) — it does not re-roll per battle. BG3 sits behind BG2
and is invisible in this scene (BG2 is fully opaque).

## Decoder result

decode_layout.py replays, from the ROM alone, starting from the
field staging: BA58(0,7,1), CB08(), B710(0,10,6), C03C(10,6), and the
palette-A restamp (below). Against battle1_entry:

- **Q3: 0/1024 cells differ — byte-exact.**
- **Q2: 28/1024 cells differ**, all of them the enemy platform strip
  (rows 18-21, cols 8-14) — see "Still missing".

Corrections to trace #3's builder notes, found while decoding:
- The DMA strip count is per-builder: BA58 copies **16** halfwords
  per row (CNT pool 0x80000010), B710 copies 10 (0x8000000A).
- B710's DMA phase covers **9** rows (loop bound first_row+9), not
  10; its 11 delta rows are as traced.
- CB08 part 3 (BD58 stamp at (16,2) from stream 0x08150ED0, gated on
  IWRAM 0x03000F48) did NOT run in this battle: the snap's row 2
  col 16 keeps part 1's 0x8166, not the stamp's 0x814F. The flag
  reads 0 in the live battle.

## 0x0806BD58 and the patch stamper 0x0806C03C (new)

0x0806BD58(sel, col, row, stream) is a byte-stream stamp primitive:
it expands a 0-terminated byte stream into entries
(sel+8)<<12 | 0x840 for bytes <= 31, (sel+8)<<12 | (byte + 0x5E)
otherwise, and DMAs the row into destA at (col,row). (Sibling
0x0806BF24 is the same with a 4-byte cap; 0x0806BDE0 adds a count
argument.) 0x0806C03C(a,b), called once from the setup at 0x8072062
as C03C(10,6) right after B710, is the decorative-patch stamper: 12
BD58 stamps at columns a+3/a+1/a+8 and rows b+2/b+4/b+6/b+8 from the
byte streams at ROM 0x08150D8C..0x08150DAE. Its stamps reproduce all
23 overwritten placeholder cells of the B710 band byte-exact. Its
last stamp's stream depends on the u32 at IWRAM 0x03000F98
(0x08150DAE if set, 0x08150DAC if clear); both bytes are <= 31, so
the written entry is 0x8840 either way. The setup blocks gated on
IWRAM 0x03000F5C / 0x03000F60 / 0x03000F58 / 0x03000F84 did NOT run
in this battle (all read 0 live; the 0x03000F5C block's BD58 stamp
at (7,7) is absent from the snap).

## The palette-A restamp (modelled; caller unidentified)

After C03C, Q2 row 10 cols 13-16 are rewritten from C03C's
809A 80BC 80A6 80B5 to A09A A0BC A0A6 A0B5 — the same tiles at
selector 2. Modelled in the decoder as BD58(2, 13, 10,
0x08150D9B); values are identical in all five captures of this
battle. The write is DMA/bulk, proven by a value-gated framework
watchpoint (GBARECOMP_ABORT_ON_MEM_WRITE_ADDR=0x0201B25A,
..._VALUE=0xA09A) NOT tripping during a verified byte-exact
reproduction of the battle on the watchpoint-armed rig — BD58-class
stamps DMA their buffer, so they never raise a CPU mem-write event.
(Rig lesson: relative savestate paths silently fail — the rig
resolves them against its own CWD; a failed load leaves the game at
the title, i.e. in attract mode, whose demo battles also show
DISPCNT 0x3F00. Always check the load result / MAP_ID.)

## Render proof

render_ground.py composites the four BG layers (decoded Q2/Q3 in a
virtual VRAM; tiles, hardware palette and the BG2/BG3 maps from the
entryproof dumps of the same battle — the BG2/BG3 maps' ROM source
is the still-unpinned scene-loader map builder). Saved to
`assets/battle-backgrounds/captures/offline_bright.png`.

- Decoder render vs the same render built from the real VRAM:
  **1,128 / 38,400 pixels differ, all inside the enemy-strip box
  (x 64-115, y 128-156)**; the other 97.1% of the frame is
  pixel-identical.
- Decoder render vs the rig's own screenshot of the battle:
  32,553 / 38,400 exact (84.8%), 71 within one 15-bit step; the
  remainder is the strip (~1,128 px) plus OBJ sprites (party,
  enemies, portrait), which a BG-only renderer does not draw. The
  real-VRAM control render scores 33,681 / 38,400 (87.7%) against
  the same screenshot, so the decoder costs exactly the strip.
- Palette recipe check: this scene's caller A index is 1 (or 3):
  shadow bank 3 matches ROM anchor+0x1060 byte-exact; banks 4-5 do
  not come from that chunk (zone-watcher swaps / remixes — trace #2).

## Still missing after trace #4

1. The enemy platform strip writer: Q2 rows 18-21, cols 8-14 are a
   copy of the ROM template at 0x08150DCA (28 u16 values) with 12
   enemy-dependent substitutions inside the repeated-value runs
   (battle1: C00D run -> C00F/C005/C005, C028 run -> .../C021/C020,
   C01D run -> C01F/C01F/C01E, C031 run -> C029 x4; cand0's battle
   substitutes different values at partly different cells). The
   writer is DMA/bulk (watchpoint-negative) and data-driven by the
   enemy group; the per-combatant iterator 0x0806C71C and the shape
   function 0x0806C1A0 are the named candidates, unread in full.
2. The caller of the palette-A restamp (BD58 sel=2 at (13,10)).
3. The scene loader's BG map builder (source of the BG2/BG3 maps) —
   the same hole as trace #2/#3's "field tilemap writer".
4. Everything still open from trace #3 (selection logic, scene byte
   +0xB source, dark bank-3 source).

# Trace #5 — 2026-11-30 (late evening): the scene map builder FOUND

Target: "Still missing after trace #4" item 3 — the writer of the
battle ground map (BG2 tilemap, VRAM 0x0800). **Found, end to end.**
The ground is built by a three-stage upload pipeline shared with
the field: a stream BUILDER appends VRAM-upload commands to a
stream buffer in EWRAM, a CONVERTER rewrites the payloads in place
from the game's packed entry format to GBA tilemap format, and a
per-frame DRAINER DMAs the commands to VRAM.

## Premise correction (the brief's framing was wrong)

The brief (following trace #4's inference) said the ground map is
written at AREA ENTRY and merely reused by battles. Measured
otherwise: in the field at the battle spot, VRAM 0x0800 differs
from the battle map in 1,613/2,048 bytes; after a Drogen→overworld
transition it differs by 1,329/2,048 on arrival and keeps churning
(the field streamer at work). During battle-entry pacing the diff
went 1,662 → 0 inside leg 3: **the battle ground is enqueued and
uploaded during the battle-entry transition**, by the same
scene-load machinery that also runs at area entry. The map is a
per-scene constant once loaded (byte-identical across all 30
battle VRAM dumps of the starting scene, 0/2,048 diffs).

## The pipeline (all addresses USA ROM)

Stream buffer: EWRAM **0x02005810**, pointer cell [0x03004190],
write cursor [0x03004194], read cursor [0x03004198], pending count
= stream[0] (u16 at the buffer base; builder increments, drainer
decrements per command). This is the same buffer trace #3 found
the attribute expander 0x08028400 writing — the "byte-per-cell
attribute grid" and the upload stream share the arena, and the
battle-exit reload signature range 0x02005A0C..0x02006291 is the
stream's tail. The staging quarters Q0-Q3 (0x02019FC0..) are NOT
involved for BG2: Q1 is all zero in field and battle-entry snaps,
and Q2/Q3 equal VRAM 0x1000/0x1800 (BG0/BG1), never 0x0800.

1. **Builder 0x080294A8** — decodes the scene's coded map data and
   appends upload commands (packed-format payloads) to the
   stream. Called by palette caller A 0x080285CC at 0x080286AE /
   0x080286CA (only when 0x08037508(MAP_ID) == 0xFF; the starting
   scene takes this path) with r0 = stream base, then again with
   r0 = scene record + 0x50; also called by caller B 0x08028770
   at 0x0802882C / 0x08028848 (the field/orchestrator path).
   Internals: bit-reader helpers 0x08029542 / 0x0802954E /
   0x0802955C, sub-decoders 0x08029658 / 0x08029730, header append
   at 0x080296EC, entry append at **0x08029850** (writes the u16
   read from the descriptor's ptrC stream at [rec+0x24] + bit
   offset into the stream at the write cursor). Signed-byte
   tables at ROM 0x080F97C8 / 0x080F97CC drive the delta paths;
   the attribute bitstream (ptrA) feeds the eor/and state at
   rec+0x34 / rec+0x36. Caller A's caller is the scene setup
   0x08073544 at 0x08073572 (trace #2).
2. **Converter 0x0802A02C** — called by caller A at 0x080286D4
   with r0 = stream base, r1 = stream[0] (0xA0 = 160 pending
   commands for the battle scene load; insn-fingerprint proof,
   ring idx 7754394, lr 0x080286D9). Walks the stream and converts
   every payload entry IN PLACE (2,304 cell conversions in the
   battle call): out = (raw & 0x3FF) | ((((raw >> 10) & 7) +
   addend) << 12) | ((raw >> 4) & 0xC00), where addend = byte
   [0x0300418C] (0 for this scene). I.e. packed entries store
   {tile:10, palette:3, flips in bits 14-15}; the converter moves
   flips to bits 10-11 and the palette (plus a per-scene addend)
   to bits 12-15.
3. **Drainer 0x080298F0** — called every frame by the frame
   handler at 0x080004DC (second caller 0x0800F060). For each
   pending command it programs DMA3 (descriptor 0x040000D4):
   - type 1 (mode word == 0x80): bulk copy — SAD = payload in
     stream, DAD = 0x06000000 | destofs, CNT = 0x80000000 |
     (size/2), programmed at 0x080299C6 / 0x080299C8 / 0x080299D2;
     preceded by a stack-pattern fill to the alt-base dest
     ((destofs & 0xFFF) | [0x030041A0 or 0x03004188] | 0x06000000,
     lands at VRAM 0x2000+, never in the 0x0800 block).
   - type 0x40 (any other mode word): column write — payload[i]
     → dest + 64*i, one cell per tilemap row, plus a stack-u32
     write per row to the alt-base dest.

Command format (u16 stream): {mode, size_bytes, dest_vram_offset,
payload...}. The BG2 ground = 32 type-1 commands touching the
0x0800 block (one per row: mode 0x80, size 0x40, destofs 0x800 +
64*row) among 136 commands parsed in the at-flip stream dump.

## Dynamic proof (watchpoints + fingerprint ring)

- DMA watchpoint (abort on write of 0x06000800 to 0x040000D8)
  fired during battle-entry leg 3 at **PC 0x080299C8** (the
  drainer's DAD write), SAD = 0x020058D6 (stream payload),
  proving drainer → VRAM 0x0800.
- Payload watchpoint (abort on write of 0x3310 to 0x020058D6)
  fired at **PC 0x0802A1CA** (the converter's store), lr =
  0x080286D9 (caller A), raw source value 0xF10.
- Packed watchpoint (abort on write of 0xF10 to 0x020058D6) fired
  at **PC 0x08029850** (the builder's entry append), lr =
  0x080296D5, value read from the ptrC stream.
- In two independent in-battle EWRAM dumps the stream payload at
  0x020058D6 starts with the map's first 8 cells byte-exact
  (0x3310 0x3311 0x3308 0x3309 0x3332 0x3333 0x330E 0x330F).
- **Full validation: replaying the at-flip stream dump
  (tools/trace5/stream_at_flip.bin) with the drainer semantics
  reproduces the entryproof VRAM 0x0800 map with 0/2,048 bytes
  differ** (tools/decode_ground.py; 136 commands parsed, stream
  consumed to offset 0x11D2). The settled-battle dumps only match
  755/2,048 — the stream is a ring and later traffic overwrites
  the payload area, so validation must use an at-flip capture.

## Q2 — ROM data source

Per-scene 16-byte descriptors at ROM **0x080F9244** (the trace #3
table), selected by 0x08028B30 into scene-record fields
+0x1C/+0x20/+0x24/+0x28 (ptrA/ptrB/ptrC/ptrD). **This scene uses
descriptor 6** (index forced to 6 when flag byte [0x030040EC] is
set — caller A sets it at entry): ptrA = 0x0830BDCE (attribute
bitstream), ptrB = 0x0830D482, **ptrC = 0x0830E6D4** (the coded
map stream the builder reads its literal entries from), ptrD =
0x083106D4. Record copies match the in-battle dump after the
+2 advances 0x08028B30 applies to ptrA/ptrB. The map is NOT in
the ROM as a raw or packed u16 grid (exact + 0x0FFF-masked +
0x03FF-masked + packed-format substring searches all negative);
ptrC is a bit-packed coded stream (first bytes: long zero runs,
then mixed literal/control values such as 0x0F00, 0x17E8, 0x0F06).

## Q4 — same writer for the field tilemaps? YES

Same pipeline, field side: caller B (the orchestrators' scene
loader) calls the same builder 0x080294A8; the converter also
runs per-frame in the field for small updates (fingerprint ring:
13 calls with r0 = 0x030041B0, r1 = 2, lr = 0x0802A9EF, from the
record updater at 0x0802A96C); the drainer runs every frame and
the field's VRAM 0x0800 churn while idling (640 B over 120
frames) is its output. The trace #2/#3 "field tilemap writer"
hole is the same builder.

## Still open after trace #5

1. **The builder's bit-level grammar for ptrC** (and ptrA's role
   per command): the one piece needed for a true from-ROM ground
   decoder. decode_ground.py therefore decodes from a captured
   stream dump, not from ROM — it is the proven extraction path
   for terrain work (capture stream at battle entry, replay,
   read VRAM 0x0800 block), but a ROM-only decoder still needs
   the builder's decode replicated (same class of work as the
   tile loader's expander 0x08029268).
2. Everything still open from traces #2-#4 (enemy-strip writer,
   palette-A restamp caller, dark bank-3 source, scene byte +0xB
   writer, per-terrain/variant selection logic) — untouched by
   this trace, as briefed.

## Trace #6 (2026-12-01) — ptrC grammar CRACKED; ROM-only ground decoder PROVEN

Tools: `tools/decode_map.py` (the decoder), `tools/trace6/sim.py`
(the simulator it wraps), `tools/trace6/census.py` (the census).
Captures in `tools/trace6/cap/`. All addresses USA ROM.

### Correction to the trace-#5 premise

ptrC is NOT a bit-packed coded stream and there is no per-ground
"coded" data at all. The ground is assembled cell-by-cell from
three descriptor inputs, none of them a map grid:

- **ptrA** = the per-cell index space. Layout: `u16 N_A`, then
  N_A bytes (one per cell), then 3 attribute bit-planes of N_A
  bits each. Cells are grouped 64 per **zone type**: cell index
  = zonebyte*64 + (subx + suby*8), subx/suby in 0..7.
- **ptrB** = the metatile index space. Layout: `u16 H`, then
  H<<2 bytes (metatile low bytes), then two bit-planes of H<<2
  bits each (the metatile's high bits).
- **ptrC** = 1,024 fixed 8-byte **metatile records** (8,192 B;
  ptrD follows immediately). A record holds 4 u16 tile entries;
  the walk reads entry (record*4 + quadrant), quadrant 0..3.
  There are NO opcodes, NO run-length, NO back-references and NO
  terminators in ptrC — the "long zero runs" seen in trace #5
  are just blank metatiles.

The decode is driven by the **zone grid** (EWRAM 0x0202B1C0,
32-wide, one byte per 256px map cell) and the build position —
which is why substring searches for the ground always failed:
the same descriptor yields different windows at different spots.

### The chain, end to end (all functions identified)

1. **Descriptor load** `0x08028B30(idx, rec)`: descriptor table
   at ROM 0x080F9244 holds **exactly 9 records** (record 9 onward
   is graphics data). If flag [0x030040EC] != 0 the index is
   forced to 6. Loads rec+0x1C = ptrA+2, +0x20 = ptrB+2,
   +0x24 = ptrC, +0x28 = ptrD, +0x2C = u16 at ptrA (= N_A),
   +0x2E = (u16 at ptrB) << 2. The descriptor index itself comes
   from `0x08028AD8`: (flag byte at ROM 0x080F92D4[MAP_ID]) >> 4;
   the same byte's low bits are subrec+0 = flags & 7.
2. **Attribute expansion** `0x08028400` (called from loader
   `0x08029094`, after DMA-clearing 0x2000 B per plane): bit-plane
   k of ptrA (bits start at ptrA+2+N_A+(N_A>>3)*k, MSB-first via
   mask table 0x080A62C4) becomes a byte plane of value 4<<k at
   0x0200D280 / 0x020131B0 / 0x02000810 (table 0x080A62CC).
3. **Metatile-hi expansion** `0x08029F9C(rec, 0x020171B0)` (called
   by palette caller A): with LEN = (u16 at ptrB) << 2, the lo
   bit-plane sits at ptrB+2+LEN, the hi at +((LEN>>3) + (LEN&7?1:0));
   masks are LSB-first (table 0x080A6354); output byte
   j = 2*hi_bit(j) + lo_bit(j), written for ceil(LEN/8)*8 bytes.
   This plane is **never cleared** — it accumulates across scenes
   (proven harmless for descriptor 6: the walk's reads stay at
   r4 <= 1,491, inside the 3,752 bytes the expansion writes).
4. **Per-map init** `0x0803C150(MAP_ID)`: seed byte
   [0x030041A4] = 35 (the fn_29658 segment-count seed),
   main record dest base (rec+0x38) = 0, record+0x50's = 0x1000.
5. **Caller A build sequence** (0x080285CC): stream base
   0x02005810; position records via `0x08028980` (main.x =
   [0x030023D4]-128, main.y = [0x030040E0]-120) and `0x08028A20`
   (rec50 at 0,0); expansion (3); builder(main) at 0x80286AE;
   if byte [scene+0x96] != 0: rewind the stream cursor by one
   u16 and builder(rec50) at 0x80286CA; converter `0x0802A02C`
   at 0x80286D4. (The field path, caller B, differs only in
   position/flags setup — same builder, same grammar.)
6. **Builder** `0x080294A8(rec)`: 32 rows. Per row: dest offset
   from `0x08029344` — destofs = ((x&0x100)<<3) + ((x&0xFF)>>2)
   + (((y&0xFF)&0xF8)<<3), plus quadrant seeds rec+0x34 =
   ((x&8)>>2)|((y&8)>>1), rec+0x36 = ((x&0x10)>>4)|((y&0x10)>>3);
   zone index from `0x08029444` — zoneidx = zone_grid[(x>>8) +
   ((y&0xFF00)>>3)]*64 + ((x&0xE0)>>5) + ((y&0xE0)>>2); then the
   segment emitter `0x08029658`; y += 8 per row. Before row 0
   the stream cursor advances by one u16 (the rewind in step 5
   cancels this for the second record exactly).
7. **Segment emitter** `0x08029658(destofs, zoneidx, rec)`:
   appends commands {0x80, size, rec+0x38 + destofs, payload};
   segment length counts come from cntA = seed byte (35) and
   cntB = ((~x)&0xF8)>>3; after each segment the column advancer
   `0x0802A860` flips the dest page (destofs ^= 0x800 pattern)
   and steps the zone index +1 (mod 32 within its row band).
8. **Cell walk** `0x08029730(idx, &cntA, &cntB, rec, mode)` —
   the heart. mode 0 = main emitter (quadrant steps 2,1; idx
   step +1); mode 2 = the twin emitter at 0x08029584 (steps 4,2;
   idx step +8). Per cell:
   hdr = ((plane_D280[idx] | plane_131B0[idx] | plane_0810[idx])
   << 8) | (ptrA_byte[idx] << 2) — the 0x02000810 byte is forced
   0 when subrec+0 == 4 or the battle flag [0x030040EC] != 0.
   r4 = (hdr + rec+0x36) & 0xFFFF;
   v = (plane_171B0[r4] << 8) | ptrB_byte[r4];
   sp12 = (v & 0x1FFF) << 3  — the metatile record byte offset.
   Then up to 4 entries are read from ptrC + ((sp12 + rec+0x34)
   & 0xFFFF) as the quadrant state (rec+0x34, rec+0x36) toggles
   through the tables at ROM 0x080F97C8 / 0x080F97CC, one entry
   per 8px sub-step; when the low quadrant bit completes, idx
   advances (+1 mode 0 / +8 mode 2) and hdr is recomputed.
   Special case: if subrec+0 in {2,3} and sp12 == 8, the entry
   is substituted by `0x08038DD0(MAP_ID, mode)` (a per-map
   special, likely animated water) — INACTIVE for descriptor 6
   (subrec+0 = 0) and not replicated in the simulator.

### Proof numbers (descriptor 6, starting scene)

- Attribute planes computed from ROM alone vs rig capture:
  **0 / 8,192 bytes differ** on each of the three planes;
  metatile plane **0 / 3,752** within the written region.
- Full caller-A simulation with ROM-computed planes (only the
  zone grid and battle position taken from the rig capture):
  upload stream matches the at-flip capture **1 / 5,570 bytes**
  — the single differing byte is stream[0], the pending-command
  count, which the drainer had already reset to 0 in the
  capture (simulator: 160). **160/160 commands match.**
- Replayed BG2 ground: **0 / 2,048 bytes differ** from the real
  VRAM ground. (Trace #5's "136 commands" was an artifact of a
  truncated 0x1200-byte dump; the full build is 160 commands:
  main 96 = 32 rows x 3 segments, rec50 64 = 32 x 2; 2,304 cells
  appended.)
- `decode_map.py 6` reproduces all of the above on demand.

### Census (all 9 descriptors, ROM-only)

Method: for each descriptor and each zone type z defined in its
ptrA space (z*64 < N_A), decode the ground a battle produces
deep inside that zone type (main-record build at the proven
anchor position over a single-zone-type grid, battle flag set).
Real battle windows mosaic up to 4 zone types; the uniform-zone
ground is the atomic unit they are built from. Full data:
`assets/battle-backgrounds/decoded/census.json`; one PNG per
distinct ground (visible 240x160 window) in the same folder,
rendered with the starting scene's tileset (byte-exact tiles
only for descriptor 6's own scenes; structural previews
elsewhere, as briefed).

| desc | N_A | zone types | distinct grounds | metatiles used (of 1,024) |
|------|------|-----------|------------------|---------------------------|
| 0 | 16,384 | 256 | 250 | 526 |
| 1 | 11,264 | 176 | 175 | 772 |
| 2 | 7,424 | 116 | 116 | 850 |
| 3 | 10,880 | 170 | 165 | 636 |
| 4 | 16,384 | 256 | 251 | 617 |
| 5 | 16,384 | 256 | 244 | 412 |
| 6 | 4,224 | 66 | 66 | 1,024 |
| 7 | 4,096 | 64 | 54 | 860 |
| 8 | 1,280 | 20 | 16 | 481 |

**Total: 1,327 distinct uniform-zone grounds.** Only 5 grounds
are shared between descriptors (all in {0,4}, {1,2,7}, {1,2},
{1,2,3,5,7,8}, {4,5}) — i.e. descriptors almost never share
grounds; each scene family has its own terrain set. Every
descriptor's ptrC is exactly 8,192 B (1,024 metatiles).

Caveat: descriptors 0-5 have N_A > 0x2000, beyond the cleared
plane size; for cell indices >= 0x2000 an unset attribute bit
reads uncleared EWRAM in-game. The census reads it as 0 (the
cleared value); bit-SET cells are exact at any index.

### Still open after trace #6

1. **The zone grid's ROM source** — the one input the decoder
   still needs per map. The grid is patched per-map by a family
   of fixup functions around 0x0802B820 (e.g. writing zone byte
   0x13 at grid offsets 0x5CE/0x5CF/0x5EE/0x5EF for one map),
   but the bulk loader was not pinned in this trace.
2. The `0x08038DD0` substitution (subrec+0 in {2,3}, sp12 == 8)
   — affects maps whose flag byte & 7 is 2 or 3 (the majority
   of MAP_IDs); needed for byte-exact grounds in those maps.
3. Everything still open from traces #2-#4 (enemy-strip writer,
   palette-A restamp caller, dark bank-3 source, scene byte
   +0xB writer) — untouched, as briefed.

## Trace #7 (2026-12-01) — descriptor ↔ tileset/palette pairing; true-colour set

Deliverables: `assets/battle-backgrounds/truecolor/` (656 renders for
descriptors 0, 1, 3, 6 + `LOOKS.md` + `PAIRING.md`); decoder
`tools/trace7/pairing.py`; pristine rig captures in
`tools/trace7/pristine/`; pairing table data in
`tools/trace7/pairing.json`.

### The pairing is per-map / per-battle, NOT per-descriptor

The descriptor (flag byte 0x080F92D4[MAP_ID] >> 4; table extent 496
MAP_IDs from caller C's table) fixes only the layout streams
(ptrA–D). Palette/tile pairing: caller B by MAP_ID at scene load,
caller C by MAP_ID (banks 12–15), caller A by a per-battle byte at
battle entry. Map counts per descriptor: 0→6, 1→22, 2→16, 3→231,
4→106, 5→104, 6→0, 7→3, 8→8.

### Battles ALWAYS use descriptor 6 — PROVEN static + dynamic

Battle entry 0x08073544 sets [0x030040EC]=1 BEFORE calling scene init
0x080284C0; descriptor loader 0x08028B30 forces index 6 when that flag
is non-zero. Trace-6 captures (rec_main.bin/rec_50.bin) hold
descriptor 6 while MAP_ID=0 (field descriptor 0). Descriptors 0–5, 7,
8 are field scene families; their pairings below are field pairings.

### Caller A index = per-battle script byte (trace-#2/#4 item closed)

Setter 0x0807287C stores its arg byte to [0x03004830+0x2E] and scene
record +0xAB and sets [0x030040EC]=1; sole caller 0x08072D4E inside
battle-start 0x08072CC4 (~60 script callers): the byte is the HIGH
byte of 0x08072CC4's u16 argument. Watchpoint writer PC 0x08072894.
Starting-area overworld battles: byte **4** (watchpoint + a pristine
power-on rig run agree). Battle entry also plants zone type
T = ROM table 0x08150B3F[byte] into the zone-grid build cell
(+0x5EF); T=9 for byte 4 (pristine grid cell reads 9).

CORRECTION to trace #4: descriptor 6's caller-A index is 4, not 1
(indices 1/3/4/5 share bank 3 ← anchor+0x1060; only 4 gives banks
4–5 as captured). A(4): bank 3 ← +0x1060 (32B), banks 4–5 ← +0x10C0
(64B); tiles rec 29 → VRAM 0xA000.

CORRECTIONS to trace #2: caller-A tiles land at VRAM 0xA000 (not
0x06007000); caller-B tile chain for MAP_ID 0 is rec 0 (ROM
0x0815327C, 512B → VRAM 0x4200), not ROM 0x0815403C/0x400B. Caller
B's pair table 0x080A62D8 holds ONE valid quad {pal 0x0819FAB4/
0x0819FF6C, tiles 0x0819F604/0x0819E1B4}; index byte 0x0300169C is
effectively always 0. Tile loader 0x08028B94 has exactly two call
sites (caller A 0x08028608, caller B 0x080287DA).

### Descriptor 6 battle recipe — PROVEN pixel-exact

Pristine run (power-on → title → quick save → inn 446 → Drogen 1 →
overworld 0 → paced battle; dumps at every stage): palette shadow =
pal_B(0) + pal_A(4) matches the battle palette on banks 3–6 EXACTLY
(bank 4's colours 12–15 rotation in the old savestate capture is the
water-cycle phase; the settled pristine capture is phase 0). Tiles:
B(0) rec 0 → 0x4200, A(4) rec 29 → 0xA000, plus battle-entry DMA
loads recs 10+11 → 0x4A00, rec 16 → 0x5C00, rec 12 tail + rec 13 →
0x6200, rec 17 → 0x7600, rec 15 → 0x7E00, rec 37 → 0xAA00, rec 39 →
0xB400, rec 38 → 0xB800 (record atlas base 0x0815327C). Assembled
ROM-only recipe renders the anchored zone-9 ground at 0/38,400
differing pixels vs the pristine capture render.

### The DMA tile loader is STILL unidentified (main open item)

Every scene loads most tiles via DMA record-atlas chunks that no
traced path produces: caller B's chain covers 4–10% of a field
family's ground tiles; the pocket (map 0) capture holds 17 chunks,
the battle 11+. The chunks match no chain in streams A/B under the
(subindex, byte2) triple format, no u32 table points at them, the
scene record holds no load list, and a VRAM write watchpoint
(0x0600B400) does not fire (DMA invisible). Identifying it is the
trace #8 candidate; it blocks true-colour renders for descriptors
2, 4, 5, 7, 8 (palettes/chains decoded in pairing.json; no rig
capture reachable for rep maps 3, 13, 54, 102, 389 this session —
the shrine gate did not open from the alcove state).

### Field palette facts

- pal_B(446) PROVEN: matches banks 1–6 of BOTH the inn capture and
  the Drogen capture taken after entering Drogen from the inn —
  interior→town transitions inside one area do not re-run caller B.
  pal_B(1) is Drogen's from-overworld stream (uncaptured this run).
- The pocket palette dump is fade-contaminated (bank-3 sequence not
  present in the ROM at all) — do not use it; the pocket VRAM is fine.
- ew_shrine.bin's shadow equals the Drogen-family palette state
  (pal_B(446) family), not a shrine scene. Mislabeled or Drogen-made.
- Captured-shadow banks outside the A/B/C stream families (0–2, 7,
  12–15 in the trace-6 capture) come from other writers; not
  ground-relevant (grounds use banks 3–5).

### Looks

21 named looks (LOOKS.md): 12 descriptor-6 battle looks + 9
field-family references. The catalogue's remaining looks (snow,
desert, cave tints, carpets, lava brick, sky) belong to the
unrendered descriptors 2/4/5/7/8.

---

# Trace #8 — the battle configuration of every area, and every distinct battle look (2026-12-01)

Goal: enumerate, for every MAP_ID, which battle configurations can
occur (script byte -> zone type + caller-A palette/tiles, caller-B
palette/tiles, battle-entry DMA set), group them into distinct
battle LOOKS, and render each look in true colour. Tools in
tools/trace8/ (callsites.py, analyze_sites.py, sites_raw.txt,
chunkmap.py, vramruns.py, enumerate.py, enumerate2/3.py,
render_looks.py, dark_validate.py, make_config.py). Outputs:
assets/battle-backgrounds/battlelooks/ (108 PNGs, BATTLE_CONFIG.md,
BATTLE_CONFIG.json, manifest.json); truecolor/LOOKS.md rewritten.

## Q1 — where battle-start's u16 argument comes from: ANSWERED

60 BL call sites to 0x08072CC4. ~54 pass hard-coded u16 constants
from their literal pools (scripted-battle handlers; parsed list in
sites_raw.txt, 33 distinct script bytes: 2,3,4,7,8,14,18,19,20,25,
32,36,42,45,47,48,49,51,55,56,60,75,76,81,83,86,87,88,90,91,93,
101,102). The rest are dynamic (below). Inside battle start: if the
word at 0x03004EE8 != 0 it REPLACES the argument (the address
occurs only in battle start's own pool at 0x08072EF4; no writer
identified). Low byte -> battle global 0x03004F50; high byte ->
the script byte (setter 0x0807287C).

Random encounters (proven dynamically in trace #7's wp8b log, read
statically here): player update -> 0x08075214 -> 0x08074ECC ->
path A 0x08074F38 or path B 0x0807505C -> 0x08074C60 -> battle
start. The full gate/byte machinery:

- 0x08075214: byte [player+0xC0] == 0 -> roll path; == 1 -> none;
  > 1 -> decrement, none (post-battle grace counter).
- 0x08074ECC: v = ROM 0x08153C15[MAP_ID]; v == 0 -> no battle
  (13 of 496 maps); v >= 2 -> game flag v must be CLEAR (no map
  has v == 1; MAP_ID 0 has v = 85). Then scene byte +0xA0
  (0x03002480): 0 -> path A, 3 -> path B, else no battle. +0xA0's
  writer is still unpinned (pristine values: battle 0, pocket 1,
  Drogen 2, inn 2 — not a static per-map byte).
- Path A (0x08074F38): step-counter roll 0x0807514C (counter
  [player+0xBC], cap 66; table8 at ROM 0x08151318 = 0,2,4,8,12,16,
  20,24) -> transform 0x08075428 (predicates 0x08075488/0x080754B4;
  possible outputs {0,1,2,4,6,8,10,12,16,20,24,32,63}) gates
  whether a battle triggers at all. Byte selection: MAP_ID 287 ->
  0x137 (byte 1); [0x030045B2] == 6 with flag 0xB2 clear -> byte 1;
  else region check 0x080754EC (rect tests 0x08075278 over tables
  0x08151C15/0x080369F4): a result in {5,9} -> return 0x0401
  (byte 4 — the starting-area case); else byte = ROM
  0x0815172C[player+0x3E] (area-code table; distinct values
  {0,1,3,5,6,7,8,9,10,11,13,14,15,26,37}).
  Reachable path-A byte set: {0,1,3,4,5,6,7,8,9,10,11,13,14,15,
  26,37} (16).
- Path B (0x0807505C, per-map scripted specials; all branch maps
  are descriptor 4/5, flag&7 = 3): MAP 200 -> 0x080752BC (flag 108
  clear -> none; else fallback); MAPs 232-235 -> 0x080752E0
  (byte 0x5C if flag 6 set else 0x3D); MAP 236 -> 0x0807530C
  (area code 0 -> none; else fallback); MAPs 171-177 ->
  0x0807532C (0 only if flag 73 set and flag 89 clear; else
  fallback); MAPs 216-223 -> 0x0807535C (byte 0x29 if flag 107
  clear, 0x2B if set); MAP 493 -> 0x08075398 (byte 0x47 or 0x63
  by bit 0 of IWRAM 0x03001864). Fallback 0x080753F0: byte = ROM
  0x0815173C[MAP_ID*2 + (area code != 0)] (the table overlaps the
  path-A table by 0x10 — one byte array, two indexings);
  0x080753C0 intercepts area code 10 -> byte 0x62.
- Dynamic scripted sites: 0x0801D186 (byte 0x3A | area code);
  0x080228F2 (byte 0x52, low 62/63/64 for MAP_ID other/269/270);
  0x08021614 and 0x080129EC (byte 0x00); 0x08014636 (byte 0x07);
  0x08074C66 in handler 0x08074C60 is the generic (byte << 8)
  entry the encounter chain uses.

Total reachable script bytes: 101, mapping to 65 distinct zone
types T = ROM 0x08150B3F[byte] (all in 0..65; zone type 62 is
unreachable from every enumerated source).

## Q2 — the battle-entry DMA record set: FIXED (dynamic proof), issuing code not isolated

The full ROM-run inventory of VRAM 0x4000-0xC000 (tools/trace8/
vramruns.py) is byte-identical across 5 independent battle
captures (pristine, cand0, entryproof battle1, ncand0, rr0 — all
MAP_ID 0, different sessions/rolls). The fixed battle load set is:
record-atlas records {10, 11, 12, 13, 15, 16, 17, 37, 38, 39, 114,
164} (114 and 164 are new vs trace #7's list; 12 loads at 0x6000
with its first 512 B overwritten) plus six common blocks not in
the atlas: ROM 0x081B2DE4 -> 0x6000 (512 B, overwrites rec 12's
head), 0x081B3A8C -> 0x8000 (5,632 B), 0x081D89A4 -> 0x9600
(800 B), 0x081B53AC -> 0x9920 (1,760 B), 0x0818121C -> 0xADC0
(1,600 B, overwrites rec 37's tail), 0x0818205C -> 0xBC00
(1,024 B; its 0xBE00 slice is byte-identical to rec 164's data).
Tiles 0-15 (VRAM 0x4000-0x41FF) are a persistent boot block,
identical in field and battle captures. MAP_ID 0's battle also
inherits the field chunk ROM 0x0816F4BC at 0x4400.

The issuing code was NOT isolated: a rig watchpoint on DMA3 DAD
(0x040000D8) with value 0x06004A00 never fired during a complete
battle entry, so these loads do not program DMA3 with the dest
directly; the trace ring shows a queued-descriptor mechanism
(descriptors written at IWRAM 0x03007CF0 by 0x080A0A68 for sprite
DMAs) and the tile loads sit earlier than the ~4,096-event ring
window before the ground upload. No ROM-side list of the record
indices exists (triple/index searches negative). Variation by
MAP_ID is asserted from the mechanism (all per-map/per-byte
variation is carried by the B and A chains), not from a second
map's capture.

## Q3 — per-area configuration and the real look count

Per-MAP_ID config (gate, descriptor, pal_B group, tiles_B chain,
path-B bytes) for all 496 MAP_IDs: battlelooks/BATTLE_CONFIG.json.
Caller-B tile chains: only 17 distinct over 496 maps; pal_B: 176
distinct bank 1-6 shadows; pal_A over the 101 reachable bytes:
154 distinct results ROM-wide, far fewer among reachable bytes.

Counting: 8,238 reachable (MAP_ID, byte) random-encounter pairs.
Grouped strictly (zone + full tile assembly + full palette) they
give 632 classes; grouped at pixel level (only the tiles and
palette banks the descriptor-6 ground actually references) they
give **85 distinct battle looks**, every one fully covered by the
measured tile stack. Scripted/dynamic bytes: 36 resolve without a
host map; 13 coincide with random-encounter looks; 23 are
scripted-only looks (byte 91 references tiles 817-847 that only a
host chain supplies; bytes 25,36,75,87,90,91,93,101 are
host-palette-dependent).

## Q4 — renders and validation

108 renders in assets/battle-backgrounds/battlelooks/
(look<NN>_<slug>_b<byte>.png), each the descriptor-6 uniform-zone
ground of its zone type with its assembled tiles + palette.

Validation of the starting-area look (MAP_ID 0, byte 4, zone 9):
assembled VRAM vs pristine capture = 0 differing bytes over every
covered range; uniform ground vs the capture's BG2 map =
0/2,048; palette banks 3-6 = 0 differing bytes (banks 1-2 differ —
other writers own them; grounds never reference them); final
render vs a reference render from the captured VRAM/PAL =
**0/38,400 px**. cand0's capture independently re-matches byte 4
(banks 3-5 and ground 0/2,048).

Second-configuration validation was attempted on the saved
dark-land battle state (loads settled: DISPCNT 0x3F00, MAP_ID 0;
fresh dumps in tools/trace8/dark_vram.bin / dark_pal.bin). Its
tile assembly matches the stack (covered diff 0 for the whole
byte family {0,1,3,4,5,6,...}, whose A chains coincide), but its
palette matches NO (MAP_ID, byte) pair under pal_B + pal_A —
exhaustive over all 496 x 256 combos, and no pal_B-only,
pair-1, or zone-swap variant matches either. Bank 3 is exactly
the bright bank 3 tinted (R same, G-5, B-6 — the early tint rule,
re-verified on the fresh settled dump; the old ncand2 bank 3
agrees byte-for-byte, so that dump was not fade-contaminated);
bank 5 = the same tint of byte 4's bank 5; bank 4 is a remix
(mostly tint, some entries foreign). Conclusion: dark-side
battles use a palette assembly outside the A/B recipe — the same
unpinned source left open by traces #2/#6 — and some of the 85
looks have dark palette twins this enumeration cannot produce.
All non-proven looks are marked STATIC-DERIVED in BATTLE_CONFIG.md.

## Q5 — LOOKS.md

truecolor/LOOKS.md rewritten: the 108-look battle list (grouped
by zone type) is now the definitive battle list; the trace #7
field-family references are kept in a clearly separated section.

## Still open after trace #8

- The dark-variant palette source (bank remix mechanism) — blocks
  dark-side palette twins of the affected looks.
- The battle tile-load issuing code (Q2) — the set is proven
  fixed on MAP_ID 0; a second map's battle capture would settle
  MAP_ID variation directly.
- Scene byte +0xA0's writer (decides path A vs B per map).
- The 0x03004EE8 battle-argument override: no writer found.
- Older leftovers unchanged (enemy-strip writer, palette-A
  restamp caller, 0x08038DD0 substitution for flag&7 in {2,3}
  field maps — battles always use descriptor 6, so it does not
  affect battle grounds).

# Trace #9 — the dark palette assembly (2026-12-01, recovery run)

Goal: pin what selects the dark battle variant at the same spot,
the exact per-bank source/transform for banks 3–7, prove the full
recipe byte-exact against tools/trace8/dark_pal.bin, and render
the dark twins of the affected looks. Tools in tools/trace9/.
This run RECOVERED the previous agent's scripts and re-ran every
one; only results reproduced by re-running are recorded here.

## Step 1 — offline numbers, re-verified (analyze_dark*.py, diff_shadow.py, ground_cmp.py)

Live-vs-live (dark_pal.bin vs the pristine BRIGHT battle capture,
tools/trace7/pristine/battle_pal.bin): banks 0,1,2,6–15 are
IDENTICAL. Bank 3 = tint(bright) EXACT (tint = R same, G−5, B−6,
clamped). Bank 5 = tint(bright) EXACT. Bank 4 = tint on entries
0–11; entries 12–15 = the tinted values rotated right by 1 — the
water palette-cycle phase (bank 4 entries 12–15 are the cycling
water colours), NOT a different source. Bank 7 is IDENTICAL
between the two live battles (both = anchor+0x1480 verbatim); the
trace-#8 "bank 7 differs" was an artefact of comparing against
the pal_B+pal_A recipe, which does not own bank 7. The earlier
"bank 4 is a remix" is likewise fully explained: tint + cycle
phase.

Zone-swap hypothesis (0x08028F48, all 256 zone bytes, three
application orders): NO zone reproduces dark banks 4–7, and no
zone reproduces dark bank 4, 5 or 7 individually from the bright
shadow. Zone swap is NOT the dark mechanism. (Bank 6 matches
trivially — it is unchanged.)

The dark battle's BG2 ground is IDENTICAL to the pristine bright
battle's (0/1024 cells; both = descriptor-6 uniform-zone 9). Same
spot, same script byte 4, same ground — only the palette differs.

## Step 2 — the shadows: shadow A stays BRIGHT; palette RAM = shadow B (check_b*.py, diff_shadow.py)

In the dark snapshot (captures/darkb_ewram.bin), shadow A
(0x02020FC0) banks 3–5 are IDENTICAL to the bright snapshot's
shadow A (the untinted recipe values; bank 4 differs only in
entries 12–15, the water phase). Shadow B (0x020211C0) banks
3,4,5 == dark palette RAM exactly. So the loaders load the same
bright palette into A in both battles; the dark values exist
only in shadow B and in palette RAM.

Shadow B is a uniform clamped per-channel OFFSET copy of A over
banks 3–5 (check_b3.py, every EWRAM capture on disk):

  capture            B-vs-A offset (banks 3,4,5)
  pristine battle    (0,0,0) — B == A
  drogen / inn /
  mapw (field)       (0,0,0)
  pocket (field)     (+2,+2,+2)
  alcove (field)     (+1,+1,+1) bank 3 only
  brightb (battle)   (+2,−5,−6)
  darkb (battle)     (0,−5,−6), and palRAM == B

So the effects system maintains B = clamp(A + offset) for an
offset state; fades show as uniform (+1/+2) steps. In the settled
dark battle the offset is (0,−5,−6) and palette RAM shows B.
In the settled bright battle (pristine) the offset is (0,0,0).
The brightb snapshot's (+2,−5,−6) is NOT a settled bright state
— it is either mid-transition or the same −5/−6 state with the
red channel at +2; rig probes below settle which.

Selector candidates from the in-battle IWRAM snapshots
(diff_ram.py): zone byte 0x030045B1 (0x12), variant 0x030045B2,
scene byte +0xA0 (0), script byte (4), battle arg 0x03004F50,
override 0x03004EE8 (0), pair byte 0x0300169C, flag 0x030040EC,
zone grid 0x0202B1C0 (0/0x2000 bytes differ) — ALL identical
between brightb and darkb. No in-battle snapshot byte separates
them; the selector acts at/before entry or lives in the effects
state itself. The (R,G,B) offset is NOT stored as an s8 or s16
triple anywhere in IWRAM (hunt_offset.py, negative).

## Step 3 — rig probes re-run (rig_field_probe.py, rig_probe3.py, rig_probe4.py)

- Palette RAM tracks shadow B in the field too (field spot,
  banks 3–5, == B at every settled check). B is the displayed
  palette; A is the source.
- A fresh random battle from the field-spot state settled with
  A == recipe EXACTLY (all banks 3–5, delta (0,0,0)) and
  palRAM == B == A + (+5,−5,−6) clamped on banks 3–5. The
  offset was then STABLE for 7,400 more frames (probe 4) — no
  decay. So there are (at least) THREE settled battle states at
  this one spot: offset (0,0,0) [pristine, trace #7],
  (0,−5,−6) [dark], (+5,−5,−6) [probes 3/4]. The G/B dim
  (−5,−6) is shared by dark/brightb/probes; the RED component
  varies 0 / +2 (brightb) / +5. The old "settled battles read
  +5 on red vs theory" trap is this same red component.
- The what_bank3.py "mystery bank 3" is the FIELD scene's bank 3
  at the spot (found verbatim in mapbuf_all2/mapbuf_ctrl/rv7/
  rv9 field captures) — a red herring, closed.
- After the battle, field shadow B bank 3 keeps changing for
  thousands of frames (palette animation cycles in B; A stays
  the field assembly) — field B is animated independently, so
  the battle offset is NOT a copy of a field B state.

## Step 4 — there are (at least) FIVE settled palette states at this spot (probes 5–7)

Re-rolled battles from the field-spot state, settled, palette
banks 3–5 vs the recipe — each is recipe + a uniform clamped
offset (bank 4 additionally carries the water-cycle rotation;
entry 0 of banks 3–4 in the (−5,−5,−5) state is 0x0003, a
backdrop write):

  state  offset        evidence
  S1     (0,0,0)       pristine capture (trace #7)
  S2     (0,−5,−6)     dark_pal.bin + darkb snapshot (= "dark")
  S3     (+2,−5,−6)    brightb snapshot
  S4     (+5,−5,−6)    probes 3/4/6/7 (no field idle; stable
                       ≥7,400 frames in probe 4)
  S5     (−5,−5,−5)    probe 5 rolls 1–6 (field idle 211–1,266 f
                       before pacing); also mapbuf_baseline/
                       ctrl/all2 and rv7/rv9 captures

Timeline (probe 6): a no-idle battle is already in its final
offset state at +200 frames and never changes again. The offset
is baked into B during the entry transition — poking B bank 3
entry 4 in a settled battle persists into palette RAM (probe 8),
so B is NOT recomputed per frame in battle.

## Step 5 — selector hunt: what did NOT separate the states

- [0x03004E1C] (u16): S1=0, S2=0, S3=2, S4=5, S5=3. It feeds a
  colour primitive at 0x080358AA (added to a red channel,
  clamped ≤31) and equals B bank 3/4 entry 0 as a pure-red
  colour in every state — a backdrop/red-level parameter, NOT
  the bank offset: poking it 5→0 in a settled S4 battle changed
  nothing after 720 frames (probe 8). Dead end as the selector.
- The effect descriptor word [0x03004E0C]: S1=0 (no effect),
  S2/S3/S4=0x18A0, S5=0x14A8 — separates S1 and S5 from the
  middle three but not S2/S3/S4 from each other.
- A watchpoint on B bank 3 entry 4 caught the per-entry blend
  engine (caller chain around 0x0803CB66 → 0x0803CD00, the
  palette-effect engine driven by the descriptors at
  0x03004E0C/0x03004E14) writing B during entry — the engine is
  generic (it also runs the field palette animation); its
  battle-entry parameters are the remaining unknown.
- Working hypothesis after step 4: the offset follows the
  field palette-animation CYCLE phase at entry (field B cycles
  with a ~7,000-frame period in probe 4; S4 = no-idle entries,
  S5 = idled entries). Probe 9 tests it directly.

## Step 6 — the cycle is real (probes 9 + 11)

Rolls at increasing field idle time K from the same state give
different settled offsets: K=0 → (+5,−5,−6); K=700/1400 →
(−5,−5,−5) family; K=2100 → red −8 family; K=2800/3500 →
(0,0,0). A global frame counter sits at IWRAM 0x03004840
(+1/frame, exact +3000 over 3000 idle frames). The offset is a
function of WHEN (in the ambient cycle) the battle starts —
not of the map, zone, script byte, or any battle parameter.

## Step 7 — the mechanism, cracked (static, full-ROM disassembly)

- Setup function 0x0803CDB0 (scene/battle setup): clears
  [0x03004E18] and [0x03004E14], sets the bank mask
  [0x03004E08] = 0x1C00 (bits 10–12 → banks 3, 4, 5), then —
  on the common path (gate byte [0x03003418] & 3 == 0, true at
  this spot) — sets the blend word
  **[0x03004E0C] = ROM table 0x080FB8CA[idx]**, where idx is
  the byte at **EWRAM 0x0202DE82** (scene data +0x2B2 from
  0x0202DBD0). Gate variants: (gate&3)!=0 with bit1 clear →
  idx 3 (word 0); bit1 set → idx 0. If scene byte +0xA0 > 1
  and MAP_ID ∉ {54, 131, 155, 187}, the word is forced 0.
  Table (u16 @0x080FB8CA): idx 0,1 → 0x14A8; 2,3 → 0;
  4,5 → 0x18A0; 6 → 0x14A8; 7 → 0x10A4; 11,12 → 0x0C60;
  13 → 0x10A4; others 0 (entry 15 = 0xDA71 is past the
  plausible range / data edge).
- Applicator 0x0803CAF0 runs per bank; for masked banks the
  per-entry blend 0x0803CD00 computes, per channel:
  **out = min(31, max(0, A_ch − W_ch) + E_ch)** where W is the
  blend word read as a BGR555 colour, A is shadow A, and the
  adds E come from [0x03004E1C..] — only the red add is ever
  nonzero in captures ([0x03004E1C]; green/blue adds read
  [0x03004E1E]/[0x03004E20] = 0 in every snapshot). Result
  written byte-wise to shadow B (the 0x03 byte the entry
  watchpoint caught). Unmasked banks/entries: plain copy
  0x0803D610. B is baked once at entry (probe 8: no per-frame
  recompute in battle). Palette RAM tracks B (step 3).
- The word as a colour: 0x18A0 = subtract (R0, G5, B6);
  0x14A8 = subtract (8, 5, 5); 0x10A4 = subtract (4, 5, 4);
  0x0C60 = subtract (0, 3, 3).
- Selector values in snapshots (idx, W, red add):
  darkb (4, 0x18A0, 0); brightb (4, 0x18A0, 2); S4 probe
  (5, 0x18A0, 5); S5 rolls (idx→0x14A8, add 3); K=2100 roll
  (0x14A8, add 0); pristine (W=0 → no effect). In the FIELD
  the idx byte advances with time (4 at K=0 → 6 at K=3000)
  and the red add advances too (1 → 3): both are driven by
  the ambient cycle that also animates the field palette.
  [0x03004E1C] is additionally the source of the pure-red
  backdrop colour written to bank entry 0 (S4: 0x0005,
  S5: 0x0003, S2: 0x0000) — consistent with the colour
  primitive at 0x080358AA.

## Step 8 — Q1/Q2/Q3 ANSWERED

Q1 (selector): the ambient cycle index byte at EWRAM
0x0202DE82, read at battle entry by 0x0803CDB0 through the
gate at [0x03003418]. THE DARK STATE = idx ∈ {4, 5}
(W = 0x18A0) with red add 0. Same spot, same everything —
the cycle phase at entry decides. (The red add's own driver
is the same cycle; its exact table/phase law was not pinned
beyond the measured values 0–5 — it is 0 in the dark state.)

Q2 (per-bank source + transform): banks 3, 4, 5 = the blend
above applied to the pal_B + pal_A recipe banks. Bank 4's
entries 12–15 additionally carry the water-cycle rotation
(phase at capture: rotated right by 1 vs the settled recipe
order — an animation phase, not a different source). Bank 6
= recipe, untouched. Bank 7 = untouched by battle entry;
in both live battles it holds the field's zone-swapper
content, anchor 0x081A0E7C + 0x1480 verbatim. The zone-swap
hypothesis for banks 4/5/7 is DEAD (step 1 numerics).

Q3 (proof): model B = blend(recipe, W, red add) reproduced
banks 3, 4, 5 BYTE-EXACT (0/16 colours differ per bank, bank 4
at its capture rotation) on five independent live battles:
S2 dark (0x18A0, 0) — i.e. dark_pal.bin banks 3–5 exact;
S3 brightb (0x18A0, 2); S4 (0x18A0, 5); S5 (0x14A8, 3);
K=2100 roll (0x14A8, 0). Banks 6–7 of dark_pal.bin: bank 6 =
recipe (identical bright/dark), bank 7 = anchor+0x1480
(identical bright/dark). The dark recipe is therefore:
**recipe (pal_B(0) + pal_A(4)) with banks 3–5 blended by
W = 0x18A0 (subtract (0,5,6) per channel, clamped) and red
add 0; bank 4 water entries at their cycle phase.**

## Step 9 — Q4: dark twins rendered + validated

- tools/trace9/render_dark_twins.py rendered **85 dark twins**
  (`look<NN>_dark.png` in battlelooks/, same numbering as
  BATTLE_CONFIG.md) — one per random-encounter look, each its
  bright sibling's ground/VRAM with the dark palette applied.
- Validation: look 23 (the starting-area look) vs the trace-#8
  dark capture (dark_vram.bin + dark_pal.bin): **0/38,400 px**
  at the capture's bank-4 water rotation (right-by-1);
  rotations 0/2/3 give 509/509/204 differing px, all in the
  water entries — the delivered twins keep the bright
  sibling's bank-4 phase, like-for-like.
- Applicability rule (Q1): a battle is dark when the ambient
  cycle index at entry is 4/5 and the red add is 0. Proven at
  the starting area; the cycle index's per-map behaviour was
  NOT enumerated for the other 84 looks' host maps, so twins
  are "the look in the dark state", applicability per map
  unverified. The 23 scripted-only looks were not twinned
  (host maps unknown).
- Correction to the trace-#9 brief's premise: the 4 files it
  called unverified dark renders (look74/80/81/97) are ordinary
  bright renders of dark-NAMED zones (dark-woven b69,
  dark-grassland b84/b99/b75) — no pre-existing dark-twin
  renders existed to re-validate.
- BATTLE_CONFIG.md/.json and truecolor/LOOKS.md updated.
  Trace-#9 tools: tools/trace9/ (rig probes 2–11,
  render_dark_twins.py, dark_twins.json, rolls/ snapshots).

---

# Trace #10 — the battlelooks renderer scramble: diagnosis (2026-12-01)

Problem (user-caught, parent-confirmed at full size): the static
battlelooks renders are wrong for at least looks 1–3
(grassland-dirt-patches b00). Top-right corner = checkerboard mess
with a house + path pieces, bottom-left = jumbled black tiles,
top band garbled — while the dominant grass zone renders fine.
Look 23 (the one pixel-proven look) renders clean. All wide
batches copied these centres faithfully (centre-diff 0 = fidelity
to a wrong source). Tools in tools/trace10/.

## Step 1 — a real byte-0 battle, captured

The battle-start argument override at IWRAM 0x03004EE8 (trace #8
Q1: nonzero word REPLACES the u16 argument) was poked to
0x00000001 on the rig at the field spot (MAP_ID 0): script byte 0,
low byte 1. The resulting battle is byte-0's real configuration
(tools/trace10/cap_byte0.py; dumps byte0_vram.bin / byte0_pal.bin):

- BG2 map == uniform_zone_ground(6, 0): **0/2,048 bytes differ.**
  decode_map's ground for zone 0 is CORRECT — the tilemap is not
  the problem.
- Palette: pal_B(0) + pal_A(0), blended with the entry blend
  state measured live (W = 0x18A0, red add 5), == captured
  palette RAM banks 3–5, **0/16 colours each**. (pal_A(4) fails
  15/16 — the byte really took.) Caller-A index confirmed = 0.
- VRAM: the static assembly (render_looks.assemble(0, 0)) differs
  from the real VRAM in **4,642 bytes, ALL inside
  0xA9E0..0xBE00**. Everything below 0xA9E0 (boot block, B chain,
  A chain rec 29 at 0xA000, the 0x6000/0x8000/0x9600/0x9920
  blocks, field chunk) and the palette are byte-exact.
- Rendered with its real VRAM, the byte-0 battle is a coherent
  autumn-forest clearing (trees, stumps, red dirt) — a completely
  different scene from the static look-1 render (green canopy +
  house). Same tilemap, different tile GRAPHICS.

## Step 2 — what the real battles actually load at 0xA9E0..0xC000

ROM-run inventories of the region (byte0_vram.bin vs the pristine
byte-4 battle_vram.bin):

BOTH bytes:
- 0xA000..0xA9E0 <- ROM 0x815E33C (caller-A rec 29)
- 0xA9E0..0xAA00 <- ROM 0x8180E3C (32 B sliver, see below)

Byte 4: rec 37 (0x81612BC) -> 0xAA00 (960 B); block 0x818121C ->
0xADC0 (1,600 B); rec 39 (0x8161A7C) -> 0xB400; rec 38
(0x816167C) -> 0xB800; block 0x818205C -> 0xBC00 (1,024 B).
Byte 0: rec 34 (0x81605FC) -> 0xAA00 (1,344 B); block fragment
0x818139C at 0xAF40; rec 30 (0x815ED1C) -> 0xB000 (3,360 B);
block fragment 0x818217C at 0xBD20.

The block fragments align perfectly with ONE common block:
**ROM 0x8180E3C -> VRAM 0xA9E0, 0x1620 (5,664) bytes, ending
exactly at 0xC000** (0x818121C = block + 0x3E0 at VRAM 0xADC0;
0x818139C = block + 0x560 at 0xAF40; 0x818205C = block + 0x1220
at 0xBC00; 0x818217C = block + 0x1340 at 0xBD20; the block does
not continue past 0xC000). Trace #8's "common blocks"
0x0818121C->0xADC0 and 0x0818205C->0xBC00 are just the parts of
this block left visible between byte 4's record overwrites, and
its "record 164" is the block's own 0xBE00 slice (identical ROM
bytes 0x818225C). The block loads in every battle; the per-zone
records load ON TOP of it.

**Trace #8's "fixed battle DMA set" is therefore wrong as a
model**: records {37, 38, 39} are byte 4's zone set, not a fixed
set. (All 5 of trace #8's captures were byte-4 battles at the
same spot, so the set looked fixed.) Records {10, 11, 12, 13,
15, 16, 17, 114} and the 0x6000/0x8000/0x9600/0x9920 blocks ARE
byte-independent (byte-exact in both captures).

## Step 3 — the record set is chosen by ZONE TYPE, not by byte

Second override capture with byte 37 (also zone type 0, a
different byte, reachable via path A): VRAM inventory of
0xA000..0xC000 is IDENTICAL to byte 0's (rec 34 + rec 30 over
the common block), ground == uniform_zone_ground(6, 0)
byte-exact, pal_A(37) palette proven 0/16 after blend.
=> chain = f(zone type T). Each zone type's ground pattern
references its own graphics records, loaded over the common
block at the fixed homes 0xAA00/0xB000/0xB400/0xB800.

Why the static renders scramble: for any zone type other than
9, the old assembly filled 0xAA00..0xBE00 with byte 4's records
{37, 38, 39} + the two visible block fragments. A zone's ground
cells that reference tiles 848..991 (VRAM 0xA9E0..0xC000) then
draw byte 4's graphics (or block fragments at wrong offsets) —
the checkerboard/house/black-tile mess. Zone 9's own references
happen to sit mostly in the correctly-loaded ranges, which is
why look 23 (and only it) is pixel-exact. The "dominant zone
renders fine" pattern = cells referencing the A-chain/common
ranges (< 0xA9E0) are correct in every look; cells referencing
the per-zone range are wrong in every look except byte 4's.

Ruled out along the way: the ground tilemap (byte-exact for
T=0), the palette recipe (byte-exact for bytes 0/37/4), caller-A
and caller-B chains (identical for bytes 0/4; the loader
0x08028B94 has exactly two BL callers, A and B, and neither
loads these records — the per-zone loads go through the queued
DMA mechanism whose issuing code remains unisolated; the fix
below is empirical and does not need it).

## Step 4 — per-zone chains measured for every reachable zone

tools/trace10/mass_capture.py: one override battle per
reachable zone type (65) at MAP_ID 0 (smallest reachable byte
per T), VRAM dumped per capture (tools/trace10/caps/). The
fixed assembly (enumerate3.layers_for / render_looks.assemble)
becomes: boot + B chain + A chain + fixed records/blocks +
**common block 0x8180E3C -> 0xA9E0 (0x1620 B)** + **chain(T)**
(the zone's records, measured). (Results and the audit of the
108 looks follow in step 5.)

### Step 5 — mass capture, chain extraction, fix, audit (2026-12-01)

**Mass capture** (`tools/trace10/mass_capture.py`): one override
battle per reachable zone type — 65 captures, smallest reachable
byte per T, arg poked `(byte<<8)|1` at the field spot (MAP_ID 0).
Every capture verified in-battle with scene record +0xAB == the
poked byte. VRAM dumps in `tools/trace10/caps/vram_b<NNN>.bin`,
index in `caps/capture_log.json`. All 65 grounds also re-validate
decode_map: capture BG2 map == uniform_zone_ground(6, T),
0/2,048 bytes differ, every T.

**The battle writes every tile the grounds reference.** Comparing
each capture against the field state's VRAM (what was in VRAM
before the battle): across all 65 zone types, ZERO referenced
tiles keep field-leftover bytes — every referenced tile in
0xA9E0..0xC000 is written by the block, the A chain, or the zone
chain. (The field state's region differs from a pristine field's
by 5,469/5,664 bytes — leftovers are real, grounds just never
use them.)

**Chain extraction** (`tools/trace10/validate_fix.py`): records
are matched whole against each capture (a record's full data
found contiguously in VRAM 0x4000..0xC000); partially overwritten
records are recovered by locating a still-wrong referenced tile's
capture bytes in ROM and adding the containing record at its
implied dest. Result: **268 chain loads over 65 zone types**
(dests 0xA000/0xA600/0xAA00/0xAC00/0xAE00/0xB000/0xB400/0xB800/
0xBA00/0xBC00), stored as `CHAINS` in `tools/trace8/enumerate3.py`
(+ `tools/trace10/chains_final.json`). Cross-checks: zone 9's
extracted chain is exactly the old stack's {37@0xAA00, 39@0xB400,
38@0xB800}; zone 0's is {rec34@0xAA00, rec30@0xB000} (step 2).
Zones 57 and 63 have EMPTY chains — block + A chain explain all
their referenced tiles. One A-chain subtlety the captures prove:
**multi-record A chains load in REVERSED stream order** — for
byte 87, tiles_A lists rec248 then rec117, both at 0xA000, and
the capture holds rec248's bytes on top of rec117's tail; the
old forward order was wrong for every multi-record byte.

**The fix** (`enumerate3.layers_for`): BOOT -> B chain -> fixed
DMA records {10,11,12,13,15,16,17,114} (37/38/39/164 dropped:
they are zone 9's chain + the block's 0xBE00 slice) -> 4 common
blocks (the 0xADC0/0xBC00 fragments dropped: block interiors) ->
COMMON BLOCK 0x8180E3C -> 0xA9E0 (0x1620 B) -> A chain REVERSED ->
CHAINS[ZONE_OF_BYTE[byte]] -> MAP-0 chunk.

**Verification** (`tools/trace10/verify_fixed.py`, through the
fixed code path):
- Look 23 (the one proven look): fixed render == delivered PNG,
  0 px differ — unchanged.
- assemble(0,4) vs the pristine byte-4 capture: 0 bytes differ
  over the whole tile VRAM 0x4000..0xC000 (the old stack only
  ever validated its covered ranges).
- All 65 mass captures: render(ground, fixed VRAM, recipe pal)
  vs render(ground, capture VRAM, same pal) = 0 px differ,
  65/65. Byte-level: every referenced tile of every zone ground
  is byte-exact vs its capture (validate_fix: 65/65, bad=[]).

**Audit of the 108 delivered looks** (`tools/trace10/audit.py`,
`audit.json`): re-rendered with the fixed stack and diffed
against the delivered PNGs — **102 of 108 were scrambled**;
only 6 were clean: looks 11, 12, 23, 70, 74, 104 (their grounds
reference only tiles the old stack happened to load correctly).
Worst cases differ in ~37,000 of 38,400 px (looks 13, 39). The
85 dark twins inherit the scramble (palette-only transforms of
the same renders). Side finding: some trace-#8 zone NAMES were
assigned from scrambled renders and do not describe the fixed
scenes (e.g. T=5 "open-water" is a desert with bones; T=19 is a
sandy shore) — names were not changed.

**Proof set** (`tools/trace10/proof/`, bright recipe renders,
each pixel-validated 0-diff against its live capture above):
fixed look 1 (T=0 forest clearing — the checkerboard/house/black
corners are gone; old render differs from the real battle in
16,409 px), fixed look 39 (T=19 sandy shore, water edge; was
37,057 px wrong), fixed look 33 (T=13 torch-lit stone interior;
was 25,358 px wrong). Old renders alongside as old_lookNN_2x.png.
The delivered battlelooks/ set was NOT re-rendered — that waits
for the user's verdict on fixed look 1. The wide pipeline and
Phase 1/2 wiring consume the same assemble(), so their source
data changes with this fix; wide centres must be re-derived
from fixed renders after the verdict.

**Still open** (unchanged): the chain's issuing code is still
unisolated (the fix is data-level: chains measured per zone type
from captures, cross-checked against the record table — every
chain load IS a loader record at a loader-legal dest). CHAINS
was measured with one byte per zone type at MAP_ID 0; for other
bytes of the same T the chain is applied after that byte's own
(reversed) A chain, the order the captures prove where A and
chain overlap was observable.
