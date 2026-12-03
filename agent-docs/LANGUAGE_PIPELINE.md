# Language pipeline feasibility (#8)

**Status after [PR #4](https://github.com/Adeelshah001/bof1-Recomp/pull/4):**
Omni on main recognizes USA, Europe, and Japan. English, French, German,
and Japanese are playable through the corresponding profiles; the Recomp
Menu follows the selected language. Europe and Japan are partial Improved
previews, not a port of the complete USA IPS. Regional save files remain
separate. See [Omni QA](OMNI_QA.md) for setup and remaining playtests.

The sections below document earlier extraction and prototype evidence.
They are not a list of currently disabled profiles. The extraction sample
covers menus, fonts, and bounded story data, not a full asset/script dump.

## USA proof

[The extractor](tools/extract_bof1r_language.py) accepts verified stock USA, Improved 2.2 USA, Europe and Japan profiles,
raw or in a ZIP with one GBA file. It verifies the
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

## Initial supported-language inventory (extraction only)

| Locale | Game ROM | Asset evidence | Project status after PR #4 |
|---|---|---|---|
| English (USA) | ABFE Improved 2.2 | Existing runtime plus USA font/menu/story sample | Existing Improved profile |
| English (Europe) | ABFX | Original selector, opening dialogue, 1,792 indexed story pointers, shared Latin font | Omni regional preview |
| French (Europe) | ABFX | Original selector, opening dialogue, 1,792 indexed story pointers, accent glyphs | Omni regional preview |
| German (Europe) | ABFX | Original selector, opening dialogue, 1,792 indexed story pointers, umlaut glyphs | Omni regional preview |
| Japanese (Japan) | ABFJ | 23 pointer-backed or bounded original menu labels; 60 matching used glyphs | Omni regional preview; full dialogue extraction still pending |

Exact ABFX ROM SHA-1: `fdc7e7b6ab680229dcd159eb4dd7d1967b9e88ee`.
Exact ABFJ ROM SHA-1: `b09dc97ab42f5e32dc6254d09b0b195295b24932`.
Both were verified against local copies rather than inferred from filenames.

ABFX yields 85 glyphs, six original language-selector labels and six opening
dialogue entries per locale. The three story indexes are separate and contain
1,792 pointers each. ABFJ uses an independent Japanese byte map and font tile
base. Keep Japanese controls, kanji and mixed-script dialogue out of V1 rather
than guessing their operand lengths. These are not full script dumps.

## Stock European runtime proof

A separate Linux build without USA-specific hooks booted the stock ABFX
ROM and reached the original localized New Game menu in English, French,
and German. This confirms the locale routes, not production support:
interpreter fallback was active, and dialogue, save persistence, later
gameplay, Windows, and patched EU behavior are unverified.

## Improved patch compatibility

The existing 2.2 IPS was verified with USA (ABFE) only. IPS checks the
write format, not the source ROM. The 186,673 targeted bytes fit in all
three carts, but stock Europe matches USA at only 31,250 of those bytes
and Japan at 125,512. In Europe the writes intersect French story data
and the English pointer table. A patcher's success message is not proof
of compatibility. No author-supplied EU or JP port has been verified.
Keep shipping profiles disabled until there is a region-native patch
and a tested clean input hash, patch hash, and patched output hash.

The Windows/Linux Omni launcher should reuse the existing pickers:
inspect the adjacent game folder by content, select a single known
compatible ROM automatically, offer a chooser if more than one matches,
and prompt for a file when none match. Keep compiled outputs and saves
separate per region. The same flow is the contract for macOS later.

## Improved regional prototype (not a release profile)

The [source-only tools](tools/improved-regional/) reproduce a 94-byte
behavioral subset on each exact retail ROM from local USA stock and
Improved 2.2 references. No ROM, original IPS, regional patch, generated
code, or assets are tracked here. `build_preview.py eu|jp STOCK_USA
IMPROVED_USA STOCK_REGION OUTPUT` rejects wrong inputs, verifies the
expected output digest, and never overwrites a file. Keep output outside
the checkout.

- Shared features: equipment weight and attack/defense fields, the
  original Improved menu frame/cursor colors, and the physical-damage
  clamp raised from 999 to the unsigned 16-bit limit (65,535).
- The [EU disassembly](https://github.com/Normmatt/bof) identifies original
  item records and their consumers. The matching JP consumers and the
  relocated clamp were checked against the verified Japanese ROM. The
  isolated clamp ran against clean and Improved USA, European, and
  Japanese images: nine boundary inputs each, including 1,200, which is
  999 unmodified and 1,200 with the change.
- Native Linux probes reached European English, French, and German New
  Game menus and the Japanese start-file menu. They are not complete
  recomp builds and can use interpreter fallback. Save/reload and native
  Windows gameplay remain unverified.
- XP and stat progression are outside this first prototype. The USA
  patch has equal or decreasing XP thresholds in both table copies for
  six of eight characters. Map both level-table consumers and test
  progression before deciding whether to carry or correct those values.
  Equipment eligibility, other balance/event changes, palette coverage,
  and localized equivalents of the English text edits remain open.
  Do not list EU/JP in Omni as supported yet.

### Progression and save/load follow-up

Both original regional level-gate routines were executed directly with
stock data and with transplanted Improved XP data. One character needs
874,000 XP to reach level 49, but the Improved tables then drop the
level-50 requirement to 185,000 (stock: 925,000). At 874,000 XP, the
stock gate blocks the second advancement; the transplanted data passes
it, and the level initializer can write 185,000 as cumulative XP when
invoked. This reproduces the underlying behavior, not an ordinary
late-game playthrough. The original USA build was not changed.

The [XP gate fixture](tools/improved-regional/verify_xp_gate.py) reproduces
the branch with local ROMs and Unicorn. The two XP table copies are not
identical after Improved and neither is included in the prototype.
Separately, both distinct seven-stat growth tables were mapped and
exercised in each region. The [growth prototype](tools/improved-regional/make_growth_preview.py)
copies those two data-only tables without touching stock XP; both rerun
through codegen with byte-identical generated C++ versus the first
prototype. On Linux each first prototype wrote a new 32 KiB in-game save
in its own path. Both growth prototypes reopened their region's saved
slot on a fresh launch and reached the same opening dialogue, with
identical resulting frames and the save files unchanged. This covers new
slot creation and reload, not mid-game save compatibility or Windows.

## Historical wiring and selector gates

1. Whole-ROM region profiles are preferable to inserting European or Japanese
   asset pointers into the USA build. Compile and boot clean ABFX with no
   USA-only mixer or widescreen hooks. Do not apply the USA Improved patch to
   ABFX/ABFJ. The Windows/Linux Omni launcher must validate a separate
   Improved patch and exact output for each supported region before exposing
   it; the unpatched EU proof is not a fallback player profile. Test the original ABFX locale screen before mapping a Recomp
   setting: verify each locale's title/menu, accented dialogue, save/reload,
   and persistence on relaunch. Keep region-incompatible saves isolated.
2. Test a separate ABFJ build and script/glyph path. Until validated, Japan is
   an extraction target, not a player-selectable option.
3. Add **Language** to the Recomp Menu only once more than one working
   language is available for the installed game profile; hide unsupported
   entries. If the native game requires a restart, label that explicitly and
   never replace another region's save.
4. Complete the tokenized dialogue reader before adding new languages. Name
   IDs and other control operands can contain a zero byte. Use
   [Normmatt's EU disassembly](https://github.com/Normmatt/bof) and
   [character map](https://github.com/Normmatt/bof/blob/master/charmap.txt)
   as research references, not as USA or JP offset maps. Verify wrapped text,
   width, names and choices in the running game before planning expansion.

### Approved Improved XP correction

USA now repairs the verified Improved image in memory before passing its
ROM to the guest. No player ROM or SRAM is rewritten. The effective ROM
hash identifies runtime caches and diagnostics, so test snapshots from
the unfixed ROM should not be reused as validation fixtures. Existing
in-game save paths and file formats are unchanged. Recomp Menu art
detection still uses the verified source identity.

The fix extends Improved's existing stock/level divisor through four
missed level ranges, restores the divisor at four isolated dips, and
splits one duplicate threshold between its two valid neighbors. The
battle thresholds are canonical: the HUD and direct level setter now
agree with them. Stat-growth tables and unrelated balance are untouched.
For the example previously dropping from 874,000 to 185,000, the corrected
thresholds are 178,367 and 185,000. All eight curves strictly increase.

The [corrected XP fixture](tools/improved-regional/verify_corrected_xp.py)
runs the original USA, European and Japanese guest gates against the
same revised curve, including one below, exactly at, and one above each
sample threshold and the level-99 cap. It also makes the EU and JP
research candidates from local input images. USA headless Linux QA
reached frame 1,649 on static dispatch and read back both corrected ROM
tables without modifying its input. These checks do not qualify EU/JP
as full player builds or replace a late-game save/playthrough.

The bounded follow-up audit did not confirm another **introduced**
Improved 2.2 bug: sampled weapon eligibility and lower growth agree with
the author's stated goals; USA dialogue pointers, location labels, and
equipment-name references passed structure checks. A separate JP
retail UI bug is verified: its level-99 status helper reads outside the
character's XP row; USA already substitutes text at the cap. PR #4 adds the JP guard and verifies the level-99 display; see
[Omni QA](OMNI_QA.md). Reports
involving the final boss or an individual damage limit in newer patch
versions were not reproduced in 2.2 and are not patched here.

## Equipment table parity candidate

The European and Japanese candidates now use Improved 2.2's exact
equipment denial masks, bow classes, and four Soul-set prices. This is a
data-only port: 13 armor permission records, 11 weapon-class records,
and four price fields per region. Both complete equipment tables now
match USA Improved; no localized names or data outside those tables
were copied. The weapon class changes let Bo keep his eligible
offhand gear with the affected bows; Improved does not categorically
ban every shield or permit every glove.

[The equipment fixture](tools/improved-regional/verify_equipment.py)
uses local verified ROMs and Unicorn to run stock and patched guest
permission gates. All 8,192 original-vs-candidate comparisons across
160 defensive and 96 offensive records and eight actors matched their
respective USA builds. The Japanese equip-confirmation branch also
verified that an already equipped Glove stayed on with the affected
bows. European weapon classification returns the branch that preserves
the offhand. Both regional recompilers generated byte-identical C++
before and after the data change. All 256 stock/candidate price
comparisons per region matched native USA buy and sell arithmetic.
A live menu check in both equip orders and a shop transaction are
still required before calling this end-to-end validation.

See [the parity tracker](IMPROVED_22_PARITY.md) for the remaining scope.

Candidate ROM identities are pinned in the region configuration and
runtime detection. The launcher does not overwrite incompatible cached
game data. Use a fresh preview install for QA, or the versioned stable
update flow once released. Do not move a save across regions.
