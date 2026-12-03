# Improved 2.2 regional parity tracker (#7)

Target: the exact retail USA, European, and Japanese GBA revisions
recognized by Omni. The pinned USA Improved 2.2 output is the behavior
reference, with the approved XP correction tracked separately. The later
2.4 changes and the optional Sara variant are not in scope.

## Verified behavior

| Slice | Europe and Japan | Evidence |
| --- | --- | --- |
| XP thresholds and two growth tables | In the merged regional preview | Both XP consumers agree; linked guest progression fixtures in [language notes](LANGUAGE_PIPELINE.md). |
| Physical damage cap | In the merged regional preview | Native boundary checks. |
| Menu frame and cursor colors | In the merged regional preview | Matching panel and selection art; does not verify world or battle palettes. |
| Equipment weight and attack/defense | In the merged regional preview | Matched native 16-byte equipment records. |
| Equipment permission, class, and prices | Draft candidate only | Both complete equipment tables match the exact USA Improved tables. The [guest fixture](tools/improved-regional/verify_equipment.py) checks every actor, equipment record, and all four changed shop prices at all 16 quantity encodings. |
| Japan's Level 99 display | In the merged regional preview | Separate stock Japanese bug fix, not an author change. |

The source comparison finds 146,303 bytes that the original USA patch
actually changes. The verified groups cover 117 equipment bytes, 3,706 XP
bytes, 910 growth bytes, seven menu color bytes, and two cap bytes. Another
141,561 differences still need classification or an explicit disposition;
byte counts do not measure gameplay completeness. The corrected XP curves
intentionally differ from broken donor thresholds.

## Next gates

1. Map native spell learn levels, fusion AP costs, Gobi and enemy/boss
   balance. Verify real guest calculations in each exact region.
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
