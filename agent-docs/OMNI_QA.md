# BOF1R Omni preview QA

The launcher now stays installed. It looks for verified USA, Europe, and Japan
ROMs in `game/`, lets the player choose when more than one is available, and
offers manual import when the requested region is missing. Each ROM compiles
into its own profile. The USA profile keeps using the existing root save path.

| ROM | Official languages | Save |
| --- | --- | --- |
| USA | English | `Saves/bof1_improved_usa.sav` |
| Europe | English, Français, Deutsch | `LocalBuild/profiles/eu/Saves/bof1_eu.sav` |
| Japan | Japanese | `LocalBuild/profiles/jp/Saves/bof1_jp.sav` |

The Recomp Menu text follows the running game, using the USA Improved
frame, cursor colors and blend with the native lettering for each region.
The language page uses Left/Right to choose and A/Enter to
confirm a restart. Save in-game first. EU-to-EU switches share the same
playthrough and change only the official locale field in recognized SRAM.
An empty European save gets the original locale signature; an unexpected
signature is not overwritten. USA and Japan are different games as far as
saves are concerned. Switch back to the previous region to find its save.

The regional previews match the verified Improved 2.2 XP curves (including
the correction from PR #3), growth tables, selected equipment stats and menu
colors, and the physical damage cap. They do not include all US-specific
script, equipment eligibility, economy, or gameplay changes. USA retains
its original patch and widescreen/mixer integration. Japan's Lv99 status
renderer now uses the native seven-digit `9999999` ceiling without looking
past an actor's XP table (4,000 guest routine cases verified).

## Verified on Linux

- Booted USA, European, and Japanese profiles through Omni with real ROMs.
- Switched English → French in the European game and Japanese → German
  across regions through the running Recomp Menu. All 32,767 other bytes
  of the European test save stayed identical. A populated midgame save is
  still a separate end-to-end check.
- Regional game builds still have some interpreter fallback, unlike the
  fully static path seen in the USA opening test.

## Gemini smoke checklist

1. Extract into a writable path with spaces and non-ASCII characters. Try
   each ROM alone, all together, and a wrong-hash ROM. Exercise the picker
   and automatic drop-in. Check that the launcher remains the launcher.
2. Play to the first save in each region. In Europe switch between English,
   Français, and Deutsch. Reload the same save slot and verify the text changes.
   Switch to Japan and then back to Europe: check title/text and save isolation.
3. Test Escape/controller B cancel, trigger/F1 opens, Left/Right changes
   the choice, and A/Enter confirms. Verify audio resumes normally afterward.
4. Smoke Japan's Status screen both below and at Lv99; progression should
   stay capped and the status screen show 9999999.
5. For equipment parity, test Bo with a Bronze Bow and HuntGL in both
   equip orders on Europe and Japan. Compare to the USA Improved build,
   and check that Gauntlet is rejected for Bo while qualifying gear is
   still accepted. Use a separate candidate install. At a shop, compare
   Soul-set prices and displayed totals at quantities one and two;
   confirm that buying and selling update the wallet correctly.
6. Test Windows on real hardware and macOS on a Mac if available. CI builds
   both Mac architectures with a synthetic game and BIOS, not player data.
   CI alone does not verify the actual game, picker, audio, or controllers.

<a id="latest-build-handoff-for-gemini"></a>

## Two-build QA for Gemini

Keep both lanes on the same QA machine, with separate install roots, settings,
generated outputs and tool/build caches.

1. **Development lane:** keep the existing build and its current update rules.
   If a new build is not ready at :00 Toronto, test the latest successful one
   and record its exact commit.
2. **Stable release lane:** once the next stable release is published, extract
   its official asset into a new empty install directory. Start the launcher
   with the shared USA, European and Japanese ROMs available under `game/`.
   Build and boot all three profiles from clean ROM inputs. Time first setup
   and compilation separately for each region and record the release tag,
   platform, package digest, and which variants reached the title. After this
   bootstrap, stay on the stable lane and update only with the Recomp's
   built-in updater. Verify the detected version, successful activation and
   save continuity when a newer release exists. A no-update result on the
   current release is not proof of successful update activation.

Both lanes use the same private, read-only collection of the three clean ROMs
and the same per-region QA saves. Keep USA, EU and JP saves separate. Run the
lanes sequentially, take a versioned backup of the QA saves, and never let two
game processes write the same save at once. If the builds cannot safely use
one shared directory, give each build a read-only view or matching ROM copies
and use the same per-region save checkpoints via controlled copies between
stopped builds. Keep separate copies if save schemas are incompatible; report
the blocker rather than overwriting a good save. Keep all files private.

At every hourly chime, post **two distinct feedback packages** to the existing
shared Drive, one labeled Development and one Stable Release. For each, record
the actual commit or release version, platform, regions, cold or warm setup,
save checkpoint, update result, and findings or blockers. If a lane cannot run
yet, report it as blocked, not passed. Do not move the established chime or
include ROMs, save files, or private paths or links in public repo records.

Regional parity changes from [PR #5](https://github.com/Adeelshah001/bof1-Recomp/pull/5)
and the Gobi follow-up in [PR #7](https://github.com/Adeelshah001/bof1-Recomp/pull/7)
remain in scope.

- For the Recomp Menu, check physical-controller open, navigation, close
  and both cues on available hardware. This is separate from implementation
  and from Muse's remapping task.
- For regional parity, prioritize live equip/unequip with Bo and an allowed
  offhand, and Soul equipment shop buy/sell prices. Exercise Karn's fusion
  AP when it becomes available. Record enemy checks only when the affected
  encounter is reached.
- Do not hunt or download a save for the first post-join Deis check.
  Log it separately when a compatible pre-join save becomes available.
- Log any Mac hardware coverage as pending unless someone actually plays on
  a Mac. Automated packaging and synthetic checks are separate evidence.

## Urgent Windows installer check

- For Windows releases that change setup or build inputs, record a timed first install from a fresh extracted Windows ZIP with only one supported clean ROM, no saves needed and no prior build outputs or tool caches. Record compilation time and time to the launched title separately, plus whether Cancel shuts down the build. A gameplay run, a cold in-game execution cache, or a synthetic CI test is not a substitute.

For historical v0.4.2 timestamp regression reproduction only, use the separate [v0.4.2 timestamp QA ZIP](https://github.com/Adeelshah001/bof1-Recomp/releases/download/v0.4.2/BOF1R-v0.4.2-windows-x86_64-timestamp-qa.zip) first. Its SHA-256 is `44ee16710f6beb4dfc0813e487d1d239431d77d0ca105782f728a50a2f61fd1b`. It preserves every file's contents from the corrected Windows package and changes only ZIP entry timestamps. It is not the stable download and must not be used as the new stable QA lane.

- Extract into a fresh directory and rename the inner install folder to `BOF1R-qa` before opening it. Make sure the full path has no spaces; the separate upstream WinLibs spaces bug is not fixed by this candidate.
- Use a clean supported ROM. Verify setup passes 81%, starts compiling instead of repeatedly re-running CMake, and opens the title screen. Capture the final log and approximate configuration/compile durations. Retain any previous install and saves.
- Record the exact artifact or its digest. Put the resulting feedback package in Drive for the normal Muse/Dots handoff.

## Launcher release quality pass

- Review the finished rework against current `main` and the exact candidate
  commit, including cross-agent changes. Require green relevant package and
  build checks for Windows, Linux and macOS before merging.
- Check a fresh ROM-only install for USA, EU and JP, record compilation and
  time-to-title separately, and verify repeat launches, cancellation where
  supported, save preservation and updater activation or safe fallback. Use
  native QA where available; label what CI covers and what still lacks hardware
  coverage. Never count Mac packaging as a Mac gameplay pass.
- Merge verified completed work, then publish the next stable release from the
  verified `main` commit. Verify that the official assets are present before
  calling it released or asking the stable QA lane to install it.

## Updates

The Recomp Menu footer shows the version and **Check for Update**. A
manual check can stage a stable update without closing the current game.
Stable Omni installs check on startup and activate a verified update
side by side before running the selected profile. A known ROM must
still be available to rebuild. If verification or compilation fails, the
launcher keeps the existing version. ROMs, settings, mods, and the original
save location remain untouched. Unreleased/private previews never
auto-switch to a stable release. No release tag is part of this QA work.
