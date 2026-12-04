# Improved 2.2 regional parity tracker (#7)

Target: the exact retail USA, European, and Japanese GBA revisions
recognized by Omni. The pinned USA Improved 2.2 output is the behavior
reference, with the approved XP correction tracked separately. The later
2.4 changes and the optional Sara variant are not in scope.

## Current verification boundary

- Stable [v0.4.6](https://github.com/Adeelshah001/bof1-Recomp/releases/tag/v0.4.6)
  includes verified European field/battle palettes, regional recruitment
  and flea-market offer changes, and two verified Japanese early battle
  palettes. It does not include the later Japanese palette PRs.
- On `main`, [#32](https://github.com/Adeelshah001/bof1-Recomp/pull/32),
  [#33](https://github.com/Adeelshah001/bof1-Recomp/pull/33) and
  [#35](https://github.com/Adeelshah001/bof1-Recomp/pull/35) now cover the
  seven verified early Japanese battle backgrounds, including the two
  original palette animations. Native Linux matched USA Improved 2.2,
  with Windows/macOS verified by CI, not native JP player playthroughs.
- On `main` but not in stable v0.4.6, [#36](https://github.com/Adeelshah001/bof1-Recomp/pull/36)
  restores the upstairs Drogen field palette. On native Linux, both
  original Japanese bedside pages retained their text while all 224
  target room palette bytes matched USA Improved. The downstairs map
  was an unchanged control. Windows/Linux/macOS CI passed; this is not
  a field-wide port.
- On `main` but not in stable v0.4.6, [#37](https://github.com/Adeelshah001/bof1-Recomp/pull/37)
  restores downstairs Drogen (map 5). It combines six original terrain
  copies with the separate three-phase fire reader; both pieces fall back
  together if the optional data fails verification. Two naturally aligned
  lighting phases each matched all 224 live USA Improved 2.2 room bytes on
  Linux with either BIOS path. Japanese lighting timing, upstairs and the
  natural next map, regional ROMs and saves stayed unchanged. Windows,
  Linux and both macOS architectures passed CI. This is not a full port.
- [#38](https://github.com/Adeelshah001/bof1-Recomp/pull/38) merged to `main` (`3bfaf46`, not in v0.4.6)
  for the Drogen exterior (map 1) base palettes only. Native Linux,
  both Mac architectures, Windows Omni and all package checks passed. Unpatched
  USA and USA Improved use the same fixed original scene lighting, while
  Japan's original lighting differs. The change keeps Japanese lighting.
  Both BIOS paths matched an independent Japanese-lighting projection in
  native Linux, with exact original dialogue pixels. Missing/corrupt data
  and all checked off-map areas retained the previous game behavior.
- Wider Japanese field/battle/art families, the audio changes actually
  present in the pinned IPS, regional-safe naming/dialogue or other
  event/code edits, live recruitment/purchases and full populated-save
  playthroughs remain unverified or only partially mapped. Ordinary
  spell-learning already matches the exact donor. Sr-3 remains held
  because the temporary actor's status XP lookup is unsafe. The byte
  inventory below is historical, not a completion percentage.

## Verified behavior

| Slice | Europe and Japan | Evidence |
| --- | --- | --- |
| XP thresholds and two growth tables | In the merged regional preview | Both XP consumers agree; linked guest progression fixtures in [language notes](LANGUAGE_PIPELINE.md). |
| Physical damage cap | In the merged regional preview | Native boundary checks. |
| Menu frame and cursor colors | In the merged regional preview | Matching panel and selection art; does not verify world or battle palettes. |
| Equipment weight and attack/defense | In the merged regional preview | Matched native 16-byte equipment records. |
| Equipment permission, class, and prices | Shipped in v0.4.2 | Both complete equipment tables match the exact USA Improved tables. The [guest fixture](tools/improved-regional/verify_equipment.py) checks every actor, equipment record, and all four changed shop prices at all 16 quantity encodings. |
| Ordinary spell-learning thresholds | Already matches exact Improved 2.2; no ROM change | [Native guest fixture](tools/improved-regional/verify_spell_learning.py): 4,950 comparisons across the USA donor, stock EU/JP and the two draft candidates. |
| Karn fusion AP | Shipped in v0.4.2 | The real confirmation and deduction routines match exact USA Improved: Shin 20, Debo 10, Doof 30, Puka 40. The [guest fixture](tools/improved-regional/verify_fusion_ap.py) checks one AP below, at, and above each cost, including all three European locale tables. |
| Eight enemy balance rows | Shipped in v0.4.2 | Ruga, Pincher, HornToad, Morteo, Rogue, Zog, Gargoyle, and D.Rider. The [guest fixture](tools/improved-regional/verify_enemy_balance.py) verifies all 18 changes and 320 native battle-initializer field comparisons, including both reduction-flag states. Live encounter QA remains. |
| Japan's Level 99 display | In the merged regional preview | Separate stock Japanese bug fix, not an author change. |

The source comparison finds 146,303 bytes that the original USA patch
actually changes. The verified groups cover 117 equipment bytes, 3,706 XP
bytes, 910 growth bytes, seven menu color bytes, and two cap bytes. Another
141,561 differences still need classification or an explicit disposition;
byte counts do not measure gameplay completeness. The corrected XP curves
intentionally differ from broken donor thresholds.

## Spell learning vs. recruitment

The tested 2.2 IPS leaves the 60-byte battle learn-level table unchanged.
The guest fixture also runs the native spell-count routine for Nina and
Bleu/Deis at every level from 1 to 99. Counts and battle announcements
match stock for the same character and level. No spell data was changed.

The donor does change Deis's recruitment record from level 19 / 31,000 XP
to level 17 / 58,000 XP. That is separate from the requirements for an
individual spell. The donor's starting XP already exceeds its level-18
threshold (51,200 XP). Keep the donor's explicit starting values separate
from the XP-curve correction, and verify the regional initializer and XP
routine before staging a change. Do not copy the full recruitment record.

**Deferred playtest (non-blocking unless a regression is found):** Use a
compatible save from before Deis joins in each region. Recruit her, win a
battle that gives XP without crossing the level-19 threshold, and compare
level, XP, and the level-up announcement with exact USA Improved 2.2. Leave
this open for Adeel or Gemini when a suitable save is available. Continue
other parity work without waiting for a save.

## Gobi recruitment in v0.4.2

This separate follow-up to PR #5 applies only the original donor's ten
changed bytes in Gobi's starting record. It changes level 15 to 22,
current/max HP from 90 to 120, current/max AP from 48 to 30, XP to 27,000,
and three additional starting fields. It does not change scripted
recruitment, saves, or the corrected XP tables. It shipped with PR #5 in v0.4.2. Use the latest build or release for Gemini QA.

Earlier in-memory overlay checks matched the native initializer in all
three variants. Candidate validation is pending with Gemini. On a fresh
EU/JP install, check the preparation output and verify that the regional
ROM differs from the previous preview at only the ten Gobi offsets. For
the native initializer, compare actor 4 fields against the pinned USA
Improved donor (entrypoints USA 0x08040AD0, EU 0x080734DC, JP 0x08040A08).
Preserve all other actor rows and the approved XP correction. If a
compatible pre-join save is available, confirm level, HP, AP and XP in
normal gameplay; do not seek out a save just for this test. At 27,000 XP
the corrected level-23 threshold is 27,391; exact threshold handling
should not be inferred from the comparison alone.

## Economy mapping notes

- The ordinary shop inventory block anchored by Winlan and its adjacent data (USA 0x22077C–0x220AFC, 896 bytes total) is identical in the exact USA donor, USA stock, EU and JP. No overlay applies there; this does not cover all market scripts.
- The mapped enemy record table has only the 18 already-shipped combat-field changes. No separate reward or drop-table patch has been identified. Flea-market transaction behavior still needs source mapping.

## Next gates

1. Map the remaining recruitment and Gobi changes. Verify gameplay and
   script effects separately from table initialization.
2. Map separate shop and flea-market tables, rewards, and event or code
   fixes. Matching the equipment prices alone does not verify availability
   or that purchases and inventory behave the same.
3. Identify the remaining world/battle palettes and art changes by their
   game consumers. Keep locale-specific artwork unless there is a
   verified equivalent of the author's visual change.
4. Audit Improved's item/spell naming and dialogue edits against the
   original English, French, German, and Japanese scripts. Preserve each
   locale and its control tokens; do not transplant English text banks.
5. Run full regional gameplay and populated-save verification before
   removing the preview label. Keep work scoped to regional parity and
   leave Muse's renderer and feedback-fix milestones separate.

The Soul Shield is priced at 4,135 by the original USA 2.2 game routines.
That might be a byte-order mistake, but no author correction for 2.2 was
verified. The candidate preserves that value rather than guessing.
