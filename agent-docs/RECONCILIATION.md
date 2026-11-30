# BOF1R game.toml reconciliation — audio mixer + coverage tables
Prepared by Muse, 2026-11-30. LOCAL PROPOSAL ONLY — nothing uploaded to Drive, nothing deleted.

## The contradiction
- **Phase 2 notes (Nov 28, verified against patched ROM):** do NOT add the IWRAM HQ audio
  mixer entries 0x030054B0 / 0x030056BC to game.toml. The mixer (ipatix SoundMainRAM,
  copied from ROM 0x08318C40 to IWRAM 0x03005200..0x030058D0) modifies itself at runtime —
  0x03005474..0x030054A4 overwrites NOP slots inside the unrolled loop at 0x030054B8.
  Baking a snapshot into static code would freeze those NOPs and break HQ audio.
  Keep both on interpreter/self-heal, or replace with a native audio hook later.
- **Root game.toml (Nov 29, Codex's later work)** declares both anyway — but differently:
  - 0x030056BC **with** `source_addr = 0x083190FC`, note: "Verified exact ROM backing in
    five live IWRAM snapshots."
  - 0x030054B0 **without** source_addr, note admits: "Mutable code in IWRAM — requires
    RAM overlay for full static."

## Evidence from the latest coverage log (root logs/, Nov 29 22:52)
- 0x030054B0 is STILL the #1 miss: bridged 10,056×, healed=false, ~51.8M interpreted
  instructions total in that run. The extra_func entry did not make it static.
- 0x030056BC does NOT appear in the misses (its neighbour 0x030056D4 does, bridged 134×).
  The source-backed translation appears to work.

## Ruling proposed
1. **Remove the 0x030054B0 extra_func entry.** It is ineffective (still the top miss)
   and is exactly the hazard Phase 2 warned about if a recompile ever snapshots live RAM.
   The mixer stays on interpreter/healing — the status quo that already boots and plays.
   The real fix is the RAM-overlay experiment (README: cut boot to 114 interpreted insns,
   but the pinned runtime doesn't recheck overlays against live RAM) or a native audio
   hook. Separate task, not this edit.
2. **Keep the 0x030056BC source_addr entry.** Different mechanism (translate from ROM
   backing, not a RAM snapshot), verified x5 snapshots, absent from latest misses.
3. **Restore Phase 2's 6 verified jump tables** that the root toml dropped
   (map_event_table_a/b/c, entity_handler_table, battle_script_table,
   battle_anim_table — 133 unique targets, 0 invalid). The root toml replaced them with
   piecemeal extra_func entries that only heal at runtime; the latest log's healed-miss
   clusters (0x0803FC58…, 0x08048898…, 0x08054B08…) are exactly what these tables reach.
   RISK: if the recompiler errors on a target covered by both a table and an extra_func,
   drop the overlapping extra_func — tables win. Verify on the next Windows recompile.

## Files
- `game.toml.proposed` — root game.toml with changes 1 and 3 applied, 2 kept.
  Everything else byte-identical to root.
