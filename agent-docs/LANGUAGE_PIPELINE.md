# Language pipeline feasibility (#8)

**USA extraction is verified. Official region support is not implemented.**
The first slice covers text and fonts only, not HUD artwork or portraits.
The native runtime continues to support its current game profile.

## USA proof

[The extractor](tools/extract_bof1r_language.py) accepts a local stock USA
or Improved 2.2 USA ROM, raw or a ZIP with one GBA file. It verifies the
exact SHA-1 and writes outside the repository. It refuses to replace
existing outputs.

Verified independently on both USA images:

- 64 original bitmap glyphs per variant: digits, uppercase, lowercase,
  period and hyphen. Each 8×16 glyph uses separate top and bottom ROM
  tiles and a stock palette. The two versions use the same layout but
  have different bitmap art. Cross-page glyphs including W–Z and y/z
  were checked on both.
- 87 decoded entries per variant: 17 title/options labels, 64 entries
  from the first location-label table and six opening dialogue entries.
  Newline and page breaks are retained. Known stock/Improved wording
  differences were confirmed, not normalized away.
- The first story table indexes 1,792 pointers (1,712 distinct addresses).
  Its remaining entries are **indexed, not decoded**. Treat those as IDs
  for the next phase, not a translation-ready script.

Example (from the repository, using an output directory outside it):

```sh
python3 agent-docs/tools/extract_bof1r_language.py /path/to/local-usa.gba /path/to/local-language-output
```

The PNG and JSON contain player-derived game data. Do not commit, upload
to public CI, or bundle them in releases. Distribute source and verified
offset profiles only.

## Next slice

1. Define a tokenized dialogue reader with explicit argument lengths.
   The name token alone shows why splitting on byte zero is wrong:
   player-name IDs can contain zero in their operands. Verify line/page
   breaks, name insertion, and a choice-bearing conversation while
   the actual game is running, then expand one text bank at a time.
2. Add a standalone, hash-gated Europe profile for English, French and
   German. [Normmatt's EU disassembly](https://github.com/Normmatt/bof)
   and [character map](https://github.com/Normmatt/bof/blob/master/charmap.txt)
   are research references, not USA offset maps. USA and Europe move by
   different amounts in different banks. Test unique characters and
   verify any reuse of asset tables against a clean local European copy.
3. Profile the Japanese release separately, including its kana/kanji
   paths. Do not reuse the Latin map: codes overlap. Each supported
   region requires independent patch/build validation and saves.
4. Test font widths, wrapping, controls, and names in real visual
   captures before exposing any language selector in the launcher.
