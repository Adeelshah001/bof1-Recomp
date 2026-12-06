# BOF1R — Unified Project Memory

**Every agent working on this project reads this file FIRST and updates
it with every change.** It is the single shared memory for the project
(Muse, Codex, OpenCode, DeepSeek Harness, and any other agent), so the
same problems are never solved — or repeated — twice.

Update rules:
- Follow the current [board coordination rules](BOARD.md#coordination-rules):
  give each agent one focused task and parallelize only independent work.
- Update this file right after every major finding, not just at the
  end of a session.
- When you change something, add it under "Current state" with the date
  and the commit hash.
- When something fails, add it under "Dead ends & lessons" with what was
  tried and the evidence. A dead end recorded here is never retried.
- Keep claims honest: only write "verified" for things checked by
  building/running AND looking at the result (see Validation below).
- Topic details live in the other agent-docs files; this file is the
  index and the memory.
- Research archive in this repo: agent-docs\MAP_BUFFER_NOTES.md and
  agent-docs\BATTLE_BUILDER_TRACE.md hold the full investigation logs;
  agent-docs\tools\ holds the test-rig driver and every analysis
  script. (Screenshots, memory dumps, save states and ROMs are NOT in
  the repo — they stay in the working folder, per the no-ROMs rule.)

## Current handoffs (2026-12-03)
- [Board](BOARD.md): Dots leads major implementation and integration, including
  regional Improved 2.2 parity. Gemini produces feedback packages for any
  available agent, not for named agents. Each agent can hold only one
  active package at a time.
  Dots and Muse use the shared board queue: claim before starting, verify
  and fix the claimed scope, and pick the next available package once free.
  Muse handles available feedback first unless Adeel changes priorities.
  Only one agent owns each package or area; see the board for the policy.
- **Dec 4 QA handoff:** [Gemini tests the published release only](OMNI_QA.md#published-release-qa-for-gemini). One package per :00 chime; use a fresh public download for first setup, then continue playing the installed release. No repo build lane.
- Mac port feasibility and next native test: [MAC_PORT.md](MAC_PORT.md).
- Local USA text/font proof and next region: [LANGUAGE_PIPELINE.md](LANGUAGE_PIPELINE.md).
- These tracks begin independently. They are not v0.3.7 release work.

## The project
Breath of Fire (GBA) "Improved" — Windows recompilation.
- Repo: https://github.com/Adeelshah001/bof1-Recomp (branch main)
- On the user's PC it lives as a local git clone at C:\Projects\bof1-Recomp
- Stack: GBARecomp (mstan/gbarecomp) v0.4.1, pinned commit
  c1a5fda36fb41c2fcba6c901692006ac69d50555. Build via
  start_bof1r_recomp.ps1 (VS x64 + CMake + Ninja): framework in
  LocalBuild\gbarecomp, recompiler output LocalBuild\BOF1R_Recomp,
  exe lands in the project root.
- A GUI launcher (launcher\launcher.cpp → BOF1R-Launcher.exe) handles
  update checks and rebuilds; see LAUNCHER.md.
- LAUNCHER REDESIGN (user decision 2026-11-30, ON HOLD): one single
  BOF1R.exe at the root — source BOF1R.cpp at root, no "Launcher" in
  the name, no launcher folder; clicking it opens the GUI, it builds
  the game, then the same BOF1R.exe becomes the game. Do NOT implement
  yet — the user will bring GUI code to develop it with.

## Hard rules (set by the user — do not break)
- NEVER delete anything in this project without his explicit permission.
- ONE build and ONE exe in the root, holding ALL changes. No side builds.
- The user supplies game files from his own legally obtained copies.
  No ROMs/BIOS/exe/saves in the repo, ever. Never download ROMs.
- Git/framework work stays on LOCAL DISK. Google Drive sync served git
  stale file contents and was the root cause of repeated patch failures;
  the Drive folder now keeps masters only (saves, ROM zip, patch 7z,
  BIOS, icon).
- Validation ownership is defined on the [board](BOARD.md#coordination-rules).
  Distinguish automated build results, live QA, and untested platforms.
  Lack of a team Mac is not a reason to hold otherwise ready Mac merges or
  releases. Do not claim native Mac playtesting until someone has done it.
- Priorities (2026-11-30): 1) optimization — DONE. 2) widescreen battle
  maps — IN PROGRESS. Everything else is parked until he raises it.
- Save states: allowed in test rigs only. The SHIPPED game has its
  save-state keys (F1–F9) and State menu removed — keep them removed.
- phase2_updates\ is OLDER than the root files. Never follow its
  "copy over root" instruction — it would regress the build.

## Verified facts
- Stock USA ROM SHA-1 b30533f68037b47d5439bab0182169e4a643a38d (4,194,304 B)
- Improved-patched ROM SHA-1 9344dcd2c815e6a5f54ead51dc45d734c3141506
  (the IPS inside the "2.4" archive is labelled 2.2 — known, unresolved)
- BIOS SHA-1 300c20df6731a33952ded8c436f7f186d25d3492
- The build extracts the stock ROM from root "Breath of Fire (USA).zip"
  and the IPS from root "Breath of Fire Improved (GBA) - RHDN 3214.7z"
  on every run. Those archives + BIOS are untracked user-side inputs.
- Framework patches are applied by the ps1 in this order:
  stage2-overlay (line-ending-fixed copy — a fresh clone fails without
  it), hidden-title-startup, wide-blank-margins, live-widescreen-toggle,
  bof1r-fixes, bof1r-wide-perf.
- Normmatt's disassembly (bof-src) is of the EUROPEAN (En/Fr/De) ROM,
  not USA. Same logic, function for function, but ADDRESSES DO NOT
  CARRY OVER — never lift a bof-src address into USA work; re-derive
  it from the USA ROM (objdump) or the generated C.

## Current state (what is in the build)
- **v0.4.6 Europe feedback handoff (2026-12-05).** The 6:54 Europe package is Unassigned and Available. Gemini’s published Linux evidence measured successful Thumb self-heals at the two Tantar dispatch points. [PR #62](https://github.com/Adeelshah001/bof1-Recomp/pull/62) stages those two Europe profile entries for review. The exact TOML delta and ROM-free [native](https://github.com/Adeelshah001/bof1-Recomp/actions/runs/47527703040) and [package](https://github.com/Adeelshah001/bof1-Recomp/actions/runs/47527705388) checks passed. A real Tantar cold-cache replay remains pending.
  EU-V046-01 remains open. Two v0.4.6 Linux runs aborted on the endgame Dragon Shrine exit with the same invalid dispatch targets. The archive lacks the instruction and register state preceding the first bad dispatch. Use the matching disposable private Europe endgame save and verify the preparation identity. Replay v0.4.6 and current main, and capture the first invalid branch, CPU mode, LR, SP, and CPSR. The invalid targets do not belong in the game’s extra-function list.
- **v0.4.6 Stable Release feedback triage (Codex, 2026-12-04).** The reported Linux ZIP checksum matches the public v0.4.6 manifest. Gemini recorded zero ROM misses on the three scoped routes, USA widescreen and EU color checks passed, and the updater detected v0.4.6 from v0.4.5. That updater check stopped at detection. The only reported defect was PAL-V046-01, a Japanese grassland scene-4 palette failure. Muse’s current package owns follow-through and [PR #35](https://github.com/Adeelshah001/bof1-Recomp/pull/35) already supplies the scene-4 path on main. Keep the published-release retest open. This triage reused existing evidence.
- **Task #22 integration checkpoint (2026-12-04, `5c897bc5`).** Both production build paths register the Fast Forward patch after the exact Quit Game dependency. The branch-only application hook was replaced with a synthetic SDL regression that exercises the keyboard cycle, repeat suppression, session retention, and software-rendered speed digits. Linux x86-64 and both macOS architectures passed the [native run](https://github.com/Adeelshah001/bof1-Recomp/actions/runs/47459869251). All three packages, Windows codegen, and the Windows updater passed [package CI](https://github.com/Adeelshah001/bof1-Recomp/actions/runs/47459873134). Open the Task 22-only PR after [Quit Game PR #40](https://github.com/Adeelshah001/bof1-Recomp/pull/40) lands. Live gameplay speed, frame pacing, physical input, and audio remain pending.
- **Task #22 Fast Forward cycle — manual Codex checkpoint (2026-12-04, `d3c97938`).** The [feature branch](https://github.com/Adeelshah001/bof1-Recomp/tree/codex/task-22-fast-forward-cycle) carries an isolated framework patch. Accept or Right advances through localized Off, 2X and 4X. Left reverses the cycle. The selection lasts for the session. Holding Turbo uses the greater of the configured and selected rates. Releasing Turbo restores the menu rate. The implementation keeps the existing input gate, frame pacing and audio draining paths.
  Both patch orders with [Quit Game PR #40](https://github.com/Adeelshah001/bof1-Recomp/pull/40) at `232b0ba6` produced identical affected sources. The candidate compiled and passed the ROM-free fixture on Linux x86-64, Intel macOS, and Apple Silicon. [Native CI](https://github.com/Adeelshah001/bof1-Recomp/actions/runs/47456250081) ran at `9bc927dc` with a separate commit that applies the candidate inside the unpacked fixture. After #40 lands, append the patch in `scripts/package-release.py` and `start_bof1r_recomp.ps1`, remove the fixture-only application, and re-run package and native checks. For live QA, compare capped guest frames per second in the same scene at each rate. Check the held binding, audio buffer health, keyboard/controller input, and Quit Game confirmation. Windows runtime and live gameplay coverage are pending.
- Live dashboard MIGRATED to GitHub (2026-12-03): the milestones/builds
  dashboard now lives at https://adeelshah001.github.io/bof1-Recomp/dashboard/
  as a static page in `docs/dashboard/` (index.html + milestones.json),
  ported from the Muse Space (same design, spinning-diamond animations,
  status key incl. Paused; page re-fetches its JSON every 2 min). All
  agents can view and update it: whoever changes task progress updates
  `docs/dashboard/milestones.json` in the same push as the BOARD.md row
  (10% steps). The Muse Space dashboard stays up until Adeel approves
  the GitHub version; GitHub Pages enablement (Settings → Pages →
  Deploy from branch main, /docs) is a one-time user step.
- **ALL agents MUST update the live dashboard (user rule, 2026-12-03):**
  the dashboard at https://adeelshah001.github.io/bof1-Recomp/dashboard/
  is the shared progress view for every agent. Before starting any task,
  publish its owner, scope and active status. After handling it, publish the
  outcome, current status and next step or blocker, even if progress is
  unchanged. Keep `docs/dashboard/milestones.json` and `BOARD.md` in the
  same push to `main`, including for QA and feedback-package claims.
  See the board's coordination rules for details.
- Finished work is handed off in a ready-for-review PR marked **Ready for merge** on the board and dashboard. Dots reviews handoffs at each hourly
  chime and merges safe work; gameplay QA happens after the merge.
- **HOURLY CHIME (staggered, Toronto time):** Gemini tests the published release at
  :00; Muse checks at :30; Dots checks at :45 and handles safe merges
  first. See the board for package claiming and build handoffs. Only
  Adeel changes or ends this temporary cadence.
- game.toml reconciled: the IWRAM audio mixer entry 0x030054B0 was
  REMOVED (baking it breaks HQ audio — it stays interpreter/self-heal);
  the 0x030056BC source entry kept; phase 2's 6 verified jump tables
  restored (9 tables / 25 extra functions). See RECONCILIATION.md.
- Fix pack: save states removed from the shipped game; fast-forward
  silence fixed (audio was muted by design during FF); save/shrine
  slowdown fixed (self-heal writes debounced to 1 per 2 s).
- Optimization DONE (see OPTIMIZATION.md): healed code compiled with
  GCC 16.2 (winlibs, staged beside the exe) instead of TCC; game
  library /O1 → /O2; fast-forward 2× → 4×.
- Field widescreen v5: sides decided per layer, with "torn" judged
  relative to each layer's own density (v4 falsely vetoed towns and
  interiors because the sparse roof/sign overlay layer looked torn).
  Verified pixel-measured in town, interior, shrine, overworld.
- Battles: WIDE SCENES WIRED (2026-12-01) — battles identify their
  look by (MAP_ID, script byte) and show the approved wide scene's
  margin entries (live tiles + live palette, so every day/night
  blend state matches); mirror-continuation (commit f0b25e54) is
  kept as the fallback for unmapped battles. Full detail in
  BATTLE_WIDESCREEN_PLAN.md's WIRING section. Rig-proven
  pixel-exact (0 px margins) in plain, sunset and dark states
  for look 23 and in sunset for look 1.
- Playtest stabilization patch (Gemini end-to-end playtest,
  2026-12-01) — VERIFIED and pushed 2026-12-01 (user-approved
  verification run): full rehearsal build clean (109/109, exe
  linked); check-release.py passes on both v0.2 ZIPs; cold-cache
  rig checks pass — Drogen exterior full 284x160 (no pillarbox),
  overworld scroll with no far-right wrap strip, Battle Victory
  screen stays widescreen, coverage shows 0 newly healed ROM
  functions (only the two known IWRAM bridges 0x030054B0 /
  0x030056D4 miss, healed_native=0), bright + dark battle frames
  0 px vs the wiring-verified build; MinGW syntax check clean.
  Contents: (1) game.toml — 11 ROM Thumb functions
  from the self-heal miss log declared static (0x0802632C,
  0x08026340, 0x08026346, 0x0802634C, 0x08027D5C, 0x08028210,
  0x08028216, 0x08068C0C, 0x08068C1E, 0x08068C28, 0x08068C2C;
  Drogen exterior / Overworld / menu). Note: IWRAM 0x030056D4
  also hits the interpreter bridge alongside 0x030054B0 (bridged
  x111 that session) despite being declared — mutable IWRAM code,
  same treatment as the mixer entry. (2) field_view.h — 512x512
  layers qualify (outdoor Drogen), band sampling covers 21 rows
  on sub-tile scroll and steps per tile column, side state resets
  on state_epoch change, a failing side drops immediately,
  DISPCNT forced-blank bails. (3) battle_view.h — IO gate relaxed
  (victory screen no longer snaps to pillarbox), immediate
  unlatch on scene change (30-frame hold removed), provider row
  math uses the full scroll_y + screen_y sum; the authored
  193-look identification is untouched. (4) main.cpp — exe path
  from the OS (/proc/self/exe / GetModuleFileNameW), no CWD
  mutation, create_directories with error_code, --rom-sha1 only
  when the caller didn't pass one, Linux heal CXX aligned to
  "c++"; title_boot.h — skipped_animation resets on epoch
  change. (5) package-release.py retries transient download
  errors; BOF1R-linux.cpp drops BASH_ENV, absolute setup path,
  PATH-resolved bash, forwards args; setup-linux.sh lowercases
  the picked file's extension, expands ~/, uses $(nproc),
  forwards "$@"; release.yml serializes on one concurrency
  group and tolerates an empty resume download. Release target:
  v0.2 (tag-triggered workflow, same route as v0.1). Push state:
  code + changelog pushed to main (dd18aaa8, 392b56b8); the v0.2
  TAG is a manual step for the user (the GitHub connector cannot
  create tags or releases) — tag main's head and push the tag,
  the workflow does the rest. Two more manual steps pending:
  the release.yml edit above (connector workflow writes 403;
  exact 2-hunk diff prepared) and deleting the unreferenced
  src/battle_grassland_data.h (delete approval timed out).
- Self-update (DWG2Recomp-style) added 2026-12-02, user-ordered
  right after the v0.2 release: starting with the first release
  that contains it, the game updates itself to each next release.
  v0.2 does NOT contain the updater (it was tagged at 311c8215
  before this landed), so v0.2 → next is one manual download;
  chaining starts with the first updater-bearing release.
  Design (smallest faithful copy of DWG2's launcher updater,
  adapted to BOF1R having no persistent launcher process — the
  game itself is the only always-present program):
  (1) Version stamp: scripts/package-release.py writes a VERSION
  file (the release tag) into every player ZIP; it is part of the
  checksummed manifest, and check-release.py passes unchanged.
  Dev checkouts have no VERSION file and never check.
  (2) Check: src/update_check.h, called from src/main.cpp on
  plain launches only (argc == 1 — rig/tooling runs pass args and
  are never interrupted), at most once per 24 h (state in
  LocalBuild/update-check.txt, which also remembers a declined
  tag so it is not re-prompted). It queries
  api.github.com/repos/Adeelshah001/bof1-Recomp/releases/latest,
  compares versions with DWG2's numeric rule (v3 == v0.3), and
  prompts before downloading (Win32 MessageBox / zenity;
  unanswerable prompt = No). Downloads are restricted to
  github.com / *.githubusercontent.com over https.
  (3) Verify + install: the platform ZIP is verified against the
  release's SHA256SUMS.txt asset (own SHA-256 implementation),
  extracted (tar.exe on Windows, python3 zipfile on Linux), and
  handed to a helper copy of the game exe
  (--apply-update <root> <stage> <pid>, the BOF1R.cpp install
  helper pattern): it waits for the game to exit, copies the new
  package over the install using the new SHA256SUMS.txt as the
  managed-file list, deletes files the old manifest owned that
  the new one dropped, and relaunches root BOF1R.exe — the new
  package's setup. Preserved, never overwritten: game-data/,
  Saves/, LocalBuild/, cache/, logs/, overlay_toolchain/,
  config.ini, SDL2.dll, icon.ico, and the user's ROM/BIOS/patch/
  CLI input files wherever they sit.
  (4) Rebuild: on Linux setup-linux.sh rebuilds and execs the
  game as usual; on Windows BOF1R.cpp now auto-starts the build
  and the install when the updater's marker
  (LocalBuild/update/pending.txt) is present and all inputs are
  in place — normal first-run behaviour is unchanged.
  (5) Fail-soft everywhere: offline, bad JSON, hash mismatch or
  extraction failure all log to logs/update.log and launch the
  game unchanged. Test hooks (DWG2_TEST_RELEASES equivalents):
  BOF1R_NO_UPDATE_CHECK=1, BOF1R_UPDATE_CHECK_NOW=1,
  BOF1R_UPDATE_API_URL=<url> (also relaxes the host allowlist),
  BOF1R_UPDATE_ASSUME_YES=1. CMake links winhttp on Windows for
  the check. The old launcher/launcher.cpp git-pull check only
  ever served dev checkouts (player ZIPs have no .git) and is
  untouched. The in-game Recomp Menu has no "Check for Updates"
  item: BOF1R's menu is framework-owned (Codex's patch), and the
  startup check covers the same ground without restructuring it.
  Verified 2026-12-02: full rehearsal build clean (109/109);
  MinGW syntax check clean for main.cpp + BOF1R.cpp; simulated
  end-to-end update on Linux — a fixture v0.2 install (new binary,
  VERSION stamp) was served a fake v9.9 release over a local
  HTTP fixture: ZIP verified against SHA256SUMS.txt, files
  swapped (VERSION → v9.9, new README sentinel in, a dropped
  fixture file deleted, root exe replaced by the new setup),
  every user-data probe (save, game-data, edited config.ini,
  ROM/BIOS inputs, LocalBuild + heal-cache probes) byte-identical
  after, and the relaunched setup ran and stopped only at the
  missing Improved IPS gate (that file exists only on the user's
  PC). Offline run (dead API URL) and no-GUI run (prompt
  unanswerable → recorded as declined) both launched the game
  normally to the title screen. One real bug was caught by the
  fixture: the release object's own "name" field precedes
  "assets" in the GitHub JSON and misaligned asset pairing —
  ParseLatest now starts the asset walk at "assets".

- Player package slimming (user-ordered 2026-12-02, "they don't
  need the whole tool chain just the recomp"; single-exe design
  unchanged — BOF1R.exe still compiles the game, then is the game):
  the Windows ZIP went 340.2 MB → 117.7 MB. The packager
  (scripts/package-release.py stage_tools/stage_mingw) now stages
  pruned folder trees in preparation/ instead of the upstream
  archives (a ZIP inside the ZIP never deflated; winlibs alone was
  273 MB of v0.2): preparation/mingw64 (drivers, cc1/cc1plus,
  collect2, the binutils CMake/the drivers invoke, sysroot headers
  + import libraries, libstdc++/supc++/ssp — ObjC/Fortran/LTO
  front-ends, gdb, bundled python, winlibs' own cmake/ctest,
  doxygen, docs and locales dropped; the kept DLL set is the PE
  import closure of the kept binaries plus the target runtime
  DLLs), preparation/cmake (cmake.exe + share/cmake-3.31 +
  license texts only), preparation/SDL2-2.32.10 (include/ +
  lib/x64 only; the 32-bit half dropped), the CLI archive as-is,
  ninja.exe as-is. Framework source drops docs/, .github/ and
  root *.md in the Windows package (its CMake-referenced trees
  stay). start_bof1r_recomp.ps1 portable mode copies the staged
  SDL2/MinGW folders into LocalBuild/overlay_toolchain instead of
  extracting archives — integrity there is the package SHA256SUMS
  manifest, which covers every staged file; the bare-checkout
  download + per-archive hash flow is unchanged. Auto-update is
  unaffected: VERSION stamp, manifest and the managed-file swap
  work the same on folder trees, and overlay_toolchain stays in
  the preserved set. Verified 2026-12-02: check-release passes
  both ZIPs (Linux ZIP unchanged); clean-room build from only
  the trimmed ZIP's contents (CLI built from the packaged
  framework, ROM/BIOS recompiled, full game build green, exe in
  the root); MinGW cross-configure with the WIN32 branch against
  the shipped SDL2.lib + straced need-lists for representative
  compiles, the link line and the exact heal command
  (g++ -O2 -std=gnu++17 -shared -Wl,--export-all-symbols) — every
  toolchain file opened has a counterpart in the pruned tree;
  rig smoke on the clean-room exe reached the title screen and
  the Drogen exterior state rendered full 284x160, 100%
  non-black, matching the v0.2 rig result. The edited ps1 could
  not be executed here (no PowerShell on the VM); its portable
  branches are if/else wrappers around the verbatim original
  blocks and want one user-side Windows run to confirm.
- Playtest polish patch (Gemini v0.2 Linux playtest + code
  audit, 2026-12-02) — VERIFIED and pushed 2026-12-02: full
  rehearsal build clean (109/109, exe linked); cold-cache rig
  A/B vs the v0.2-verified build on identical inputs — battle
  entry, 24 battle rounds and battle exit 0 px, Drogen
  exterior full 284x160 (margins 100% non-black, 31/3
  colours, matching the v0.2 baseline), misses unchanged
  (only 0x030054B0 / 0x030056D4, healed_native=0); overworld
  walks differ from the verified build only by single margin
  strips inside the new drop-debounce window (3 of 60 sampled
  frames), and a 900-frame east walk sampled every 3 frames
  shows no isolated black flash in either build; MinGW
  syntax check clean; BOF1R-linux.cpp clean under
  -Wall -Wextra -Wwrite-strings; check-release passes the
  Linux ZIP assembled from the patched tree (the Windows ZIP
  could not be assembled in the VM that day — the MinGW
  cross-compiler vanished with a mid-task VM replacement and
  the apt mirror would not serve the package index; the
  packaging code itself is untouched by this patch and
  passed on both ZIPs in the slimming run). Contents:
  (1) field_view.h — band_filled_percent() now steps over
  EVERY touched tile column (first>>3 .. (first+width-1)>>3):
  the old 8px-step loop never sampled the outermost partial
  column at sub-tile scroll phases (east phases 3-7, west
  1-5) — that unsampled wrapped column is the far-right
  grass strip over ocean; proven by a unit harness running
  the old and new sampler over fixture VRAM (only that
  column filled: old 0%, new 25%, east scroll_x & 7 = 7
  included). The tilemap offset is masked to 64 KB VRAM.
  Side drops are debounced over 3 frames: a mid-scroll dip
  no longer closes a side for the whole 5-frame reopen hold
  (the left-margin black flash while walking); sides == 0,
  forced blank and epoch changes still box immediately.
  (2) battle_view.h — io_signature() rejects DISPCNT forced
  blank; the dead Latch::absent / Latch::last_frame fields
  (write-only since the stabilization patch) are removed;
  the authored margin provider falls through to the mirror
  when the look's whole margin row is zero padding (rows
  28..31 of every look, 20..27 of most) so a vertical shake
  wrapping scroll_y up there no longer paints tile 0 — no
  shipped data row is all-zero, so real authored data is
  never overridden. battle_looks_data.h INVESTIGATED,
  unchanged: looks 85..107 are the 23 scripted-only scenes
  from trace #8 — real, approved wide scenes whose
  (MAP_ID, script byte) pairs are absent from the pair
  table because the generator enumerates random-encounter
  pairs only (gen_battle_looks.py emits pair entries only
  for looks with n_pairs > 0); scripted battles therefore
  use the mirror fallback today. They are not dead data
  (~11.7 KB), and a centre-hash scan cannot substitute for
  the missing pairs: centre hashes collide across looks
  (21 collision groups; margins differ within a group —
  the patch-roll siblings), so a hash-only match cannot
  pick the right margins. Wiring them needs the 54
  scripted call sites' (MAP_ID, byte) pairs enumerated
  into the table — future trace work, not a data trim.
  (3) Linux cleanups — BOF1R-linux.cpp gains <cstdlib> and
  a writable "bash" buffer (kills -Wwrite-strings);
  setup-linux.sh expands only a leading ~/ in typed paths
  (~otheruser/... is no longer rewritten to $HOME);
  main.cpp defaults the runtime's existing
  GBARECOMP_COVERAGE_JSON / GBARECOMP_MISS_FRAG env knobs
  to <install>/logs/recomp_coverage_ABFE.json and
  recomp_master_misses_ABFE.toml.frag via SetDefaultEnv,
  so the coverage/miss logs land in logs/ instead of the
  caller's CWD — no CWD mutation reintroduced; rig-proven
  (both files in logs/, none in the install root, where
  the pre-patch build leaves them in the root).
- IWRAM heal failures root-caused; one of two fixed (user's
  v0.3-era Windows session logs, 2026-12-02; supersedes the
  stabilization entry's 0x030056D4 note). The two permanent
  self-heal failures (mixer 0x030054B0 bridged x10419,
  0x030056D4 x66, 53.6M interpreted insns that session) have
  different causes. (1) 0x030056D4 was a config bug: its
  [[extra_func]] had no source_addr, and an IWRAM addr without
  a source silently produces no function in gba_recompile.
  Its "mutable IWRAM code" note was wrong — twelve live IWRAM
  snapshots (title/overworld/battle, two builds) show
  [0x030056B0,0x03005720) byte-identical to the ROM blob
  (SoundMainRAM: ROM 0x08318C40 -> IWRAM 0x03005200) and never
  changing at runtime. Fixed like 0x030056BC with
  source_addr = 0x08319114; the finder now also covers the
  0x030056F0 continuation fragment. Rig proof (title music,
  4200 frames): distinct misses 2 -> 1, 56D4 bridges 55 -> 0,
  interpreted insns 101.0M -> 82.0M, title music non-silent
  (RMS 1521), battle/Drogen frames 0 px vs the
  polish-verified build, 0 ROM misses. (2) The mixer
  0x030054B0 CANNOT be fixed by any snapshot mechanism:
  framework RAM heal is env-gated (GBARECOMP_RAM_OVERLAY_HEAL,
  default off, and the failure path is silent — the PC is
  marked failed with no log line). Forced on, both PCs heal
  and interpreted_insns reads 0 — but the mixer's
  unrolled-loop slots (0x030054B8..0x030055D8) were caught
  toggling between the ROM NOP state and the patched state
  during ordinary title playback (176 bytes), and the runtime
  never rechecks a healed overlay against live RAM, so a RAM
  heal goes stale exactly like a static bake (whose ROM bytes
  are the NOPs). Do NOT enable RAM overlay heal for this game
  and do NOT declare the mixer in game.toml. The native mp2k
  hook (Parked) remains the only sound fix; it would also
  remove the dominant remaining emulation cost (4.2M
  interpreted insns / 820 mixer bridges inside one 220-frame
  menu-close window). Menu-exit black measured on the rig:
  62 frames of pure black inside a 112-frame guest
  transition, frame-identical before/after this fix — the
  game's own menu-close field reload, not a recomp bug;
  longer wall-clock stretches on a slow machine are pacing,
  addressed only by the mixer hook.

- v0.3.7 unified feedback round (Gemini's second package; it tested
  the staged 2500a42/7d2f7ac build over 62 cold-cache sessions) —
  triaged and fixed 2026-12-03 (Muse); lands on main BEFORE the
  v0.4 tag, so v0.4 carries these too. All 19 items were verified
  against main; the package's "already fixed since v0.3.5" list
  needed no action. FIXED: (1) Windows install/update from a folder
  with non-ASCII characters — --apply-update dispatches from the
  wide argv before it is freed, the wide argv is null-terminated,
  and path logging uses a throwing-safe helper; (2) the Windows
  build script refreshes its staged SDL2/MinGW copies when an
  update is pending instead of keeping stale tools forever;
  (3) setup-linux.sh installs the game binary with mv -f (cp -n
  could keep a stale binary); (4) check-release.py accepts the one
  bundled patch file inside private packages; (5) updater manifest
  paths are sanitized — no .., backslash, drive-letter or absolute
  escapes from the install root; (6) six more Field Menu functions
  pre-compiled in game.toml: 0x08062400, 0x0806246C, 0x08068C30,
  0x08068D78, 0x08068D94, 0x08068DA6 (the last two are the save-menu
  siblings from the #4 audit); (10) RunProcess: an interrupted
  waitpid no longer reports false success or leaves a zombie, and
  a child that overflows the capture cap is killed instead of
  hanging the wait; (11) VERSION is stamped last in an update, so
  a failed copy leaves the old version and the update retries;
  (12) the download-URL host check also rejects @, : and
  backslash; (13) release-JSON string parsing honors backslash
  escapes; (14) WaitForProcess can no longer signal the whole
  process group (pid <= 0) or wait out a recycled pid, and a failed
  zip extraction removes the zip and staging folder; (15) silent
  update checks use a 30/30/20/20 per-phase timeout split;
  (16) the field band scan guards a zero width; (18) the setup
  guide is version-stamped at package time ({version} token) and
  setup-linux.sh drops stale build caches like the Windows script;
  (19) null/size guards in title_boot.h and battle_view.h.
  REJECTED with reasons: preserving a "game" folder in the updater
  (no manifest path lives there; the guard would freeze future
  files), per-side field flash state + a win-density cache (no
  repro; measurement-tuned code), the mixer bus-call refactor
  (byte-exact gate; the package itself reports the mixer clean),
  and the JSON depth walk (the parse is already bounded to the
  assets array). MILESTONES verified but NOT implemented (user
  go/no-go): (7) battle perf — the framework's Ordered fast path
  IS forfeited whenever a tilemap provider is installed, and
  neither battle_view nor menu_view ever calls
  publish_read_only_wide_bg_providers; a fix needs the publish
  call + an invariance audit + a perf measurement. (8) Task 3.8 —
  the root cause stands as recorded in field_view.h (the game
  streams only ~16px past the viewport); Gemini's clamp +
  mirror-provider design is the 3.8 work item. (9) Task 4.5 —
  centre-hash claim checked against the shipped table: ZERO
  collisions between the scripted set (looks 85–107) and the
  mapped set (0–84), BUT looks 87 and 107 share one centre hash
  with DIFFERENT margin art, so a first-match scan would paint
  look-107 battles with look 87's margins; 21 of 23 unlock
  cleanly, the 87/107 pair needs a tiebreak or stays on the
  mirror fallback. VERIFIED: full rehearsal build; coverage walk
  (title, file select, Quick Save, Item→Use, Item→Rare, full
  menu-sub walk, battle, Drogen) FULLY_STATIC / 0 misses /
  0 interpreted on the patched build, vs exactly the 3
  Rare-cluster misses (0x08068D78/D94/DA6, 27,440 interpreted
  insns) on unpatched main; 15 captures 0 px vs the main build;
  MinGW syntax pass clean; offline blackhole update check still
  fails soft in ~5.5 s; updater unit tests pass; check-release
  proven against a synthetic private package (old checker fails
  the .ips assert, new one passes the manifest loop).

## Parked
- Native audio hook (mp2k): the framework detects this game's sound
  driver and an uncalled native mixer exists, but the per-game adapter
  is NOT built. Design: MIXER_NATIVE_HOOK_DESIGN.md. Do not start until
  priorities 1–2 are done and the user raises it.
- A 3-layer release setup (working build / stable build / GitHub
  releases / release-manager program, like his DWG2Recomp) comes LATER —
  only when he shares the details.

## Battle terrains (summary — full detail in BATTLE_TERRAINS.md)
- Decision: generated wide scenes per terrain, game centre byte-exact.
- Catalogue: 49 reference panels ≈ 15–20 distinct grounds; the rest
  are tints/wall variants. Animated water/lava/torch sheets not yet
  catalogued.
- The ground is built fresh each battle: fixed base + decorative patch
  roll. Bright palette stored RAW at ROM 0x1a1e7c (one of 55 palette
  blocks at 0x1a0c7c–0x1a7a7c); the dark variant is COMPUTED
  (red same, green −5, blue −6). Tiles stored RAW at ROM 0x15e33c,
  shared with the field tileset. Palette banks: plain = bank 3,
  water = bank 4, rocky water-edge = bank 5.
- Builder trace (2026-11-30, static analysis — full detail in
  ~/workspace/bof-drive-assessment/tools/BATTLE_BUILDER_TRACE.md):
  the ground is NOT built by the battle code (battle.s) — it is built
  by the engine/scene loader (USA 0x0800xxxx–0x080Bxxxx), the same
  machinery that loads field scenes. No pool in the battle code region
  references VRAM BG2, the tilemap staging buffer, or the palette
  shadows; all 36 staging-buffer and 78+69 palette-shadow users are
  engine-side. (Both claims CORRECTED by trace #3 below: palettes and
  tile graphics are scene-loaded, but the ground LAYOUT is built at
  battle entry by battle-setup code, and the battle region does hold
  staging-buffer pools.)
- Palette loading (USA, read from the ROM): one-bank loader at
  0x0802411C copies 32 B (one 16-colour bank) verbatim via CpuFastSet
  from ROM anchor 0x081A0E7C + byte offset into palette shadow A
  (EWRAM 0x02020FC0), then mirrors A → shadow B (0x020211C0).
- Builder trace #2 (2026-11-30, static — full detail in the trace
  file): the byte-stream decoder at USA 0x08028D14 is a PALETTE
  chunk loader (correcting trace #1), called ONLY by the scene-load
  family — never at battle start. The battle reuses the scene
  loaded when the area was entered (which is why the only big
  EWRAM rewrite is the battle-EXIT reload). Scene loading works on
  a global record at IWRAM 0x030023E0 (MAP_ID u16 at +0xA4 =
  0x03002484). Palette selection is all table/stream-driven from
  the anchor: banks 1–6 by MAP_ID (caller B, 0x08028770), banks
  3–5 scene overlay by a per-scene byte (caller A, 0x080285CC —
  index 0 = one chunk from anchor + 0x1000, the grassland block),
  banks 12–15 by MAP_ID (caller C, 0x080291F4). Tiles load via
  0x08028B94: 6-byte records at ROM 0x0819D980 point into tile
  data at base 0x0815327C — caller A index 0 resolves to ROM
  0x0815E33C, the exact grassland tile address found by byte
  search. A zone grid in EWRAM (0x0202B1C0, 256-px cells, read by
  0x08023F5C) picks a variant byte via ROM table 0x081A7A7C, and
  0x08028F48 then swaps palette banks 4–7 in both shadows — the
  banks that differ between bright/dark battles. Offline palette
  + tile recipes are now fully written down in the trace file;
  still missing: the tilemap/layout builder (no traced loader
  writes a tilemap), the ROM source of caller A's per-scene index
  byte, and the dark bank-3 source.
- Builder trace #3 (2026-11-30 evening, static + rig — full detail
  in the trace file): **the layout builder is FOUND.** The battle
  ground is written at BATTLE ENTRY into staging quarters Q2+Q3
  (EWRAM 0x0201AFC0/0x0201B7C0; Q0/Q1 keep the field scene, and the
  battle-exit reload restores staging byte-exact) by a family of
  row-band writers (0x0806B710, 0x0806BA58, 0x0806CB08) called from
  the battle scene setup code around 0x08071Fxx–0x080720xx — the
  same setup tree that triggers palette caller A. Proof: framework
  mem-write watchpoint tripped at PC 0x0806B83A mid-build. The
  layout data is a single fixed block at ROM 0x08150C68 (the only
  descriptor of its form): header {destA=Q2, width 32, destB=Q3,
  width 32}, a 6-phase tile strip table at 0x08150C78 (entries
  0x8041–0x8046, DMA'd in 10-cell strips), then per-row
  0-terminated u16 DELTA streams from 0x08150CC0 — each written
  entry = 0x8000 | (palette selector <<12) | 0x40 + delta, the
  delta packing tile offset + flip/palette bits. Two consecutive
  battles at one spot had IDENTICAL ground rows (only 4 enemy-strip
  cells differed), so the big per-battle differences seen earlier
  are the bright/dark VARIANT (palette bits are packed into the
  entries), chosen by the setup routine at entry; the exact
  selector (MAP_ID / zone / battle type / RNG) is NOT yet pinned,
  and no RNG use was observed in the builder. Still missing: the
  FIELD (Q0/Q1) visual tilemap writer, the setup routine's
  selection logic, the full delta-block map, caller A's byte
  source (Q3 — writers 0x08028AD8/0x08028B30 ruled out), and the
  dark bank-3 source (Q4 — all 3 remaining decoder callers now
  ruled out too: ordinary caller-B pair0 loads to bank 1; only
  the partially-read palette-effects library remains unexamined).
- Builder trace #4 (2026-11-30 late evening, static + rig — full
  detail in the trace file): **the offline decoder/renderer is
  built and proven** (`tools/decode_layout.py`,
  `tools/render_ground.py`). Replaying the setup from the ROM alone
  reproduces the battle staging with **Q3 byte-exact (0/1024) and
  Q2 at 28/1024 differing cells** — the only miss is the enemy
  platform strip (Q2 rows 18-21, cols 8-14: a ROM template at
  0x08150DCA plus enemy-dependent substitutions; writer is DMA/bulk
  and still unidentified). New pieces decoded: the byte-stream
  stamp primitive 0x0806BD58 and the patch stamper 0x0806C03C (its
  12 stamps reproduce all 23 patch cells byte-exact), plus a
  palette-A restamp of the row-10 patch (modelled as a selector-2
  stamp; caller unidentified, write proven DMA-class by a
  value-gated watchpoint NOT tripping on a byte-exact reproduction).
  Corrections to trace #3: BA58's DMA strip is 16 cells/row (B710's
  is 10), B710's DMA phase is 9 rows, and CB08 part 3 did not run in
  this battle. **Bigger correction: the staging quarters are the
  battle UI + decal layers (BG0/BG1), not the ground texture** —
  the visible ground is BG2's map at VRAM 0x0800 (scroll 264,0),
  built by the scene loader, byte-identical across 4 captures of
  this scene (it does not re-roll per battle), and not held in
  EWRAM; its ROM source is the same still-unpinned map builder as
  the field tilemap writer. Render proof: the decoder's 240×160
  render (`captures/offline_bright.png`) differs from the same
  render built from real VRAM at exactly 1,128/38,400 pixels, all
  inside the enemy-strip box; against the rig's screenshot of the
  same battle it scores 84.8% exact (control from real VRAM:
  87.7%; the rest is OBJ sprites). This scene's palette caller A
  index is 1 (bank 3 = anchor+0x1060 byte-exact).
- Builder trace #5 (2026-11-30 late evening, rig watchpoints +
  insn-fingerprint ring — full detail in the trace file): **the
  scene map builder is FOUND — the BG2 ground writer is a
  three-stage upload pipeline.** (1) Builder **0x080294A8**
  decodes the scene's coded map stream and appends VRAM-upload
  commands to a stream buffer at **EWRAM 0x02005810** (the same
  arena as trace #3's attribute grid; staging Q0-Q3 are NOT
  involved for BG2). Called by palette caller A at 0x080286AE/C8
  (starting scene takes this path) and by caller B at
  0x0802882C/48 — so the FIELD tilemaps use the same builder
  (Q4: yes). (2) Converter **0x0802A02C** (caller A at
  0x080286D4) rewrites payloads in place from packed entries
  {tile:10, palette:3+addend [0x0300418C], flips in bits 14-15}
  to GBA format. (3) Drainer **0x080298F0** (frame handler call
  at 0x080004DC) DMAs each command to VRAM — type-1 bulk copies
  and type-0x40 column writes; command format {mode, size_bytes,
  dest_vram_offset, payload}. Watchpoint-proven at every stage
  (builder store PC 0x08029850, converter store PC 0x0802A1CA,
  drainer DAD write PC 0x080299C8 → VRAM 0x06000800). **Premise
  correction: the battle ground is enqueued/uploaded during the
  battle-entry transition** (field VRAM 0x0800 ≠ battle map,
  1,613/2,048 bytes; diff goes 1,662 → 0 inside entry leg 3), not
  pre-built at area entry. ROM source: descriptor table
  0x080F9244, **this scene = descriptor 6** (flag [0x030040EC]
  path): ptrC = 0x0830E6D4 is the coded map stream, ptrA =
  0x0830BDCE the attribute bitstream; the map is not stored raw
  or packed anywhere in ROM. Validation: replaying an at-flip
  stream capture with the drainer semantics reproduces the VRAM
  ground map **byte-exact (0/2,048)** — `tools/decode_ground.py`
  is the proven extraction path (capture stream at battle entry
  → replay → ground). Still open: the builder's bit-level
  grammar for ptrC, needed for a true ROM-only decoder.
- Builder trace #6 (2026-12-01 — full detail in the trace file):
  **ptrC grammar CRACKED; ROM-only decoder DONE and proven.**
  Correction to #5's premise: ptrC is not a coded stream — it is
  1,024 fixed 8-byte metatile records (4 u16 entries each; no
  opcodes/RLE/terminators). The ground is assembled cell-by-cell:
  ptrA holds the per-cell index space (64 cells per zone type),
  ptrB the metatile index space, and the walk (0x08029730) is
  driven by the per-map **zone grid** (EWRAM 0x0202B1C0) + build
  position. Attribute planes (0x08028400) and the metatile-hi
  plane (0x08029F9C → 0x020171B0) are computed from ptrA/ptrB.
  `tools/decode_map.py` replicates the whole chain: descriptor 6
  stream matches the at-flip capture 1/5,570 bytes (only the
  drained pending-count byte) and the ground is **0/2,048
  byte-exact from ROM-computed planes**. Census over all **9
  descriptors** (table 0x080F9244 holds exactly 9): **1,327
  distinct uniform-zone grounds**, only 5 shared between
  descriptors; PNG per ground in
  `assets/battle-backgrounds/decoded/` + census.json. Still
  open: the zone grid's ROM bulk loader (per-map fixups at
  0x0802B820 found, bulk source unpinned) and the 0x08038DD0
  substitution for maps with flag byte & 7 in {2,3}.
- Builder trace #7 (2026-12-01 — full detail in the trace file +
  `assets/battle-backgrounds/truecolor/PAIRING.md`): **descriptor
  ↔ tileset/palette pairing DONE.** The descriptor fixes only
  the layout streams; palettes/tiles pair per MAP (caller B/C by
  MAP_ID) and per BATTLE (caller A by a script-supplied byte —
  setter 0x0807287C, byte = high byte of battle-start 0x08072CC4's
  u16 arg; starting-area battles = byte 4, correcting trace #4's
  "index 1"). **Battles always use descriptor 6** (battle entry
  sets [0x030040EC]=1 before scene init; loader 0x08028B30 forces
  6) — proven static + dynamic; no MAP_ID maps to 6 in the field.
  Descriptor 6 recipe PROVEN pixel-exact on a pristine rig run:
  palette = pal_B(0) + pal_A(4) (banks 3–6 exact), tiles = B rec 0
  + A rec 29 + battle-entry DMA records {10, 11, 12t+13, 15, 16,
  17, 37, 38, 39}; anchored zone-9 render = 0/38,400 px vs the
  capture. True-colour renders: 656 PNGs (descriptors 0, 1, 3, 6)
  in `assets/battle-backgrounds/truecolor/` + LOOKS.md (21 named
  looks: 12 battle + 9 field-family). STILL OPEN (trace #8
  candidate): the per-scene DMA tile loader — every scene loads
  most tiles through it (caller-B chain covers only 4–10% of a
  field family's ground tiles); descriptors 2, 4, 5, 7, 8 have
  decoded pairings but no renders until it is found or their
  scenes are captured on the rig. Corrections banked: trace #2's
  caller-A tile dest (0xA000, not 0x06007000) and caller-B tile
  record (rec 0, not 0x0815403C); the pocket palette dump is
  fade-contaminated (do not use); ew_shrine.bin is a Drogen-family
  palette state, not the shrine.
- Builder trace #8 (2026-12-01 — full detail in the trace file +
  `assets/battle-backgrounds/battlelooks/BATTLE_CONFIG.md`):
  **every area's battle configuration enumerated; 85 distinct
  battle looks.** The script byte's source is fully traced:
  random encounters pick it via the player-update chain
  (gate table ROM 0x08153C15[MAP_ID]; path A byte = ROM
  0x0815172C[area code], or 4 via the region check, or 1 via two
  special cases; path B = per-map branches in 0x0807505C with
  fallback ROM 0x0815173C[MAP_ID×2+bit]); scripted battles pass
  constants at 54 call sites (33 distinct bytes); 101 reachable
  bytes total → 65 of 66 zone types (62 unreachable). The
  battle-entry tile set is FIXED — atlas records {10, 11, 12, 13,
  15, 16, 17, 37, 38, 39, 114, 164} + 6 common blocks
  (0x081B2DE4→0x6000, 0x081B3A8C→0x8000, 0x081D89A4→0x9600,
  0x081B53AC→0x9920, 0x0818121C→0xADC0, 0x0818205C→0xBC00) —
  byte-identical VRAM inventory across 5 independent captures;
  its issuing code was not isolated (no DMA3-DAD programming;
  a descriptor queue exists at IWRAM 0x03007CF0). 8,238
  (MAP_ID, byte) pairs collapse to **85 pixel-distinct random-
  encounter looks** + 23 scripted-only looks = **108 true-colour
  renders** in `assets/battle-backgrounds/battlelooks/` (per-area
  table in BATTLE_CONFIG.json; LOOKS.md rewritten as the
  definitive battle list). Starting-area look re-proven
  (0/38,400 px); all other looks STATIC-DERIVED. Also open:
  scene byte +0xA0's writer (path A/B selector) and
  the 0x03004EE8 battle-arg override (no writer found).
- **Trace #9 (2026-12-01): the dark palette is SOLVED.** It is
  not another palette source: at battle entry the game's blend
  engine (setup 0x0803CDB0, blend 0x0803CD00) transforms recipe
  banks 3–5 in shadow B: per channel out = min(31, max(0,
  ch − W_ch) + add_ch), where W is a BGR555 word from ROM table
  0x080FB8CA picked by an ambient cycle index byte (EWRAM
  0x0202DE82, gate [0x03003418]) and the red add is
  [0x03004E1C]. The dark state = index 4/5 (W 0x18A0 = subtract
  R0/G5/B6) with red add 0; the same spot also yields sunset
  (red +2/+5), deep-night (W 0x14A8 = subtract 8/5/5) and plain
  (W 0) battles — the selector is WHEN the battle starts in
  the field's ambient cycle, not where. Proven byte-exact
  (banks 3–5, 0/16) on 5 live battles; **85 dark twins rendered
  (`look<NN>_dark.png`), starting-area twin pixel-exact vs the
  dark capture (0/38,400 px)**. Bank 4's "remix" was its water
  palette-cycle rotation; bank 7 is field-inherited
  (anchor+0x1480), untouched by battle entry. Not pinned: the
  red add's exact cycle law (measured 0–5) and the cycle
  index's per-map behaviour (proven at MAP_ID 0 only).
- **Trace #10 (2026-12-01): the battlelooks renders were
  SCRAMBLED — renderer FIXED; set + twins + wide set REBUILT
  (see the end of this bullet).** The
  trace-#8 tile stack filled VRAM 0xA9E0..0xC000 with byte 4's
  records for every scene, so non-dominant zones drew with the
  wrong graphics (checkerboard/house/black corners the user
  caught in looks 1–3). True model, proven on 65 live override
  captures (one per reachable zone type, battle-arg override
  0x03004EE8): common block ROM 0x8180E3C -> 0xA9E0 (0x1620 B,
  every battle), caller-A chain in REVERSED stream order, then
  a per-zone-type record chain (268 loads / 65 types; CHAINS in
  tools/trace8/enumerate3.py). Fixed `layers_for`: every
  referenced tile of every zone ground byte-exact vs capture
  (65/65), look 23 unchanged (0 px), assemble(0,4) == pristine
  capture over full tile VRAM (0 B). **Audit: 102 of 108 looks
  were scrambled** (only 11, 12, 23, 70, 74, 104 clean); the 85
  dark twins inherit it. Proof set (fixed looks 1, 39, 33 —
  forest clearing / sandy shore / torch-lit interior, each
  0-diff vs its own live capture) in tools/trace10/proof/.
  **Fixed rebuild DONE (2026-12-01, user approved the proof
  scenes): all 108 looks re-rendered from the fixed assembly
  (tools/trace10/rebuild_looks.py; regression gate: the 6 clean
  looks 0 px differ; every old-vs-new diff matches audit.json
  exactly, 108/108); the 85 dark twins re-rendered from the
  fixed assembly + trace-#9 blend (look 23 twin vs the dark
  capture 0/38,400 px at the matching bank-4 rotation). Wide
  set rebuilt from the fixed centres (tools/widebuild/
  rebuild_wide_fixed.py): 193/193 maps — all 108 bright looks
  (incl. 74/80/81/97) + 85 dark twins — every map centre-diff
  0 px and margin tiles 100% in-set; determinism spot-checks
  byte-identical; 8 spot visuals read clean (wide/PROGRESS.md,
  FIXED REBUILD section). Pre-rebuild scrambled PNGs preserved
  in tools/trace10/pre_rebuild_backup/. Wiring DONE
  2026-12-01 (user approved the samples): see the WIRING
  section of BATTLE_WIDESCREEN_PLAN.md.
- The game's small RNG: 4-byte state at IWRAM 0x03000800 (EU
  sub_8002830). Whether the patch roll uses it is unproven.
- RAM hunt closed (2026-11-30): no map buffer in EWRAM (chunk-
  boundary watch), no selector byte, and the 0x02018C00 ≤3-valued
  field is a working buffer whose edits never reach a battle
  (details under Dead ends). The builder's input must be traced in
  the code, not in RAM.

## Dead ends & lessons (never repeat)
- No RAM selector byte picks the battle background (7 candidates poked,
  zero effect). The scene is read from map data at battle start.
- The map is NOT in EWRAM/IWRAM as a tile-ID grid (4 pattern searches
  empty). EWRAM 0x02018C00..0x02019150 is a FALSE lead — proven by an
  identical-input control run producing the identical battle. Battles
  re-rolled from a state are DETERMINISTIC: any proof needs an
  identical-input control, or a dice-roll difference will fake a win.
- Chunk-boundary watch (2026-11-30): full-EWRAM dumps every ~8 tiles
  while walking the open overworld — crossing 128/256-px grid lines
  changes NOTHING map-shaped in EWRAM (4 battle-free pairs, ≤71 B
  non-audio each vs a 22 B stationary baseline). No RAM chunk buffer
  exists; the map streams from ROM. The only large EWRAM rewrites on
  the overworld are the battle-exit scene reload (fixed signature,
  incl. the 0x02019FC0 2 KB and 0x0201AFC0 4 KB buffers). Detail:
  tools/MAP_BUFFER_NOTES.md in the assessment workspace.
- The 0x02018C00 field retested ACROSS a map transition (2026-11-30):
  a fill survives ENTERING a town (the field is not reloaded at map
  entry) but is erased by the exit/overworld reload, and the
  edit-vs-control battles came out byte-identical (same screenshot,
  palette and VRAM hashes). The field is a load-path-dependent
  working buffer. Lead closed from both directions.
- Palette traps: dumps taken mid-fade read +5 on every colour; settled
  live battles read +5 on the RED channel vs theory. Settle ~400
  frames; compare live-vs-live only.
- No pointer to the palette table base (0x1a0c7c), the grassland block
  (0x1a1e7c), or the grassland tiles (0x15e33c) exists anywhere in the
  USA ROM — all access is anchor 0x081A0E7C + computed byte offset.
  Don't hunt for direct pointers again.
- The EWRAM 0x02019FC0 tilemap clear (EU sub_80CE018, fills it with
  0xF1FF) is a magic-animation scratch clear, NOT the ground builder.
- The dark-palette tint is NOT in the palette bank loader (it copies
  verbatim) and there is no 0x7C00-mask colour math anywhere in the
  disassembly. Trace #2 audited the shadow writers (decoder/bank-
  loader mirrors, the 0x08028F48 bank swapper, the palette-effects
  library at 0x08002C00–0x08005400 incl. the asymmetric fade stepper
  0x08002E44): NO per-channel constant-subtract transform exists in
  any function read. Scene variants elsewhere in the system are
  assembled from data at bank granularity, so the dark bank 3 is
  most likely data-assembled too (inferred) — but its exact source
  is still unpinned. Do not re-audit the same writers. Trace #3
  update: the 3 remaining decoder callers (0x08010BE2, 0x0804AE7E,
  0x0804AF52) are now ruled out too — all are ordinary caller-B
  pair0 palette loads (record = sub-record, dest bank 1, table
  0x0819FAB4 / stream 0x0819FF6C). Only the unread members of the
  palette-effects library (0x08002C00–0x08005400) remain
  unexamined.
- Rig lesson (trace #3): the framework's CPU mem-write trace and
  watchpoint (GBARECOMP_ABORT_ON_MEM_WRITE_ADDR) do NOT see
  DMA/CpuFastSet bulk writes — watchpoints on Q1 and on VRAM never
  tripped in a full battle cycle because those paths are
  DMA-filled. Watchpoint a CPU-written cell (the Q2 arena interior
  worked) or use snapshot diffs for DMA paths.
- The title/quick-save flow must be driven VISUALLY step by step —
  blind key sequences land in the attract-mode loop.
- Test-rig input: run_frames ignores input unless set_keyinput carries
  the held value first.
- /tmp is wiped between sessions — keep captures, states and dumps in
  the workspace, never only in /tmp.
- The first grassland battle wiring was claimed "verified" from a
  thumbnail while its margins measured 100% black (user caught it).
  Hence the pixel-measure rule above.

## Next steps
1. Battle terrains: find how the builder reads map data — (a) DONE,
   negative: no EWRAM chunk buffer (overworld chunk-boundary dumps
   show no map-shaped change while walking); (c) DONE, negative: the
   0x02018C00 field is erased by map transitions and its edits never
   change a battle (byte-identical control); (b) DONE (trace #2):
   there is NO battle-start graphics call — the scene (palette +
   tiles) is loaded at area entry by the scene-load family, and the
   offline palette + tile recipes are written down in the trace
   file. Trace #3 update: the tilemap/layout builder is FOUND
   (battle ground: builder family at 0x0806B710+ writing delta
   streams from the fixed ROM block 0x08150C68 into staging
   Q2/Q3 at battle entry — see the Battle terrains section).
   Trace #5 update: the FIELD (Q0/Q1) tilemap writer is FOUND —
   it is the same upload pipeline as the battle ground (builder
   0x080294A8 → converter 0x0802A02C → drainer 0x080298F0 via a
   stream at EWRAM 0x02005810; see the Battle terrains section),
   and `tools/decode_ground.py` extracts any scene's ground
   byte-exact from a stream capture. Trace #6 update: the
   builder's grammar is CRACKED and `tools/decode_map.py`
   decodes grounds from the ROM alone (descriptor 6 proven
   0/2,048; census: 1,327 distinct uniform-zone grounds across
   all 9 descriptors — see the Battle terrains section).
   Remaining unknowns before a full offline render: the battle
   setup routine's per-terrain/variant selection logic, the ROM
   source of caller A's per-scene index byte (scene record
   +0xB), the dark bank-3 source, the zone grid's ROM bulk
   loader, and the 0x08038DD0 substitution (maps with flag
   byte & 7 in {2,3}). Then capture each terrain as the game
   renders it and generate the wide versions.
   Trace #7 update: caller A's byte is PINNED (per-battle script
   byte; starting area = 4) and the descriptor-6 battle pairing
   is PROVEN pixel-exact with 656 true-colour renders + 21 named
   looks delivered — see the Battle terrains section. The one
   big unknown left is the per-scene DMA tile loader (blocks
   true-colour renders for descriptors 2, 4, 5, 7, 8).
   Trace #8 update: the battle side is DONE — every area's
   battle configuration enumerated, 85 distinct battle looks +
   23 scripted-only looks rendered (battlelooks/). Remaining
   battle unknowns: the dark-variant palette source and the
   battle tile-load issuing code (set proven fixed). The
   per-scene DMA tile loader still blocks FIELD renders for
   descriptors 2, 4, 5, 7, 8 only.
   Trace #9 update: the dark-variant palette is SOLVED and its
   85 dark twins are rendered (see the Battle terrains
   section). Battle unknowns left: the tile-load issuing code
   only (set proven fixed), plus the minor red-add cycle law.
   Trace #10 update: the "proven fixed" load set was WRONG —
   the renders were scrambled for 102 of 108 looks; the
   renderer is now fixed and capture-proven (see the Battle
   terrains section). Fixed rebuild DONE 2026-12-01 (user
   approved): looks + dark twins re-rendered, wide set rebuilt
   from fixed centres (193/193, all gates pass — see the
   Battle terrains trace-#10 bullet).
2. DONE (2026-12-01): generated scenes are wired into battles —
   (MAP_ID, script byte) identification + centre-hash proof,
   authored margin entries primary, mirror fallback kept. See
   BATTLE_WIDESCREEN_PLAN.md's WIRING section.
3. After 1–2: remind the user about the parked native audio hook.

---

**Native mixer hook — A/B FAILED, do not retry as scoped (2026-12-02):** The framework's `mp2k_native_mix` does NOT match BOF's driver revision, despite the layout qualification in MIXER_NATIVE_HOOK_DESIGN.md. Proven over 15,890 scored ticks (verify-mode sweep of all 18 ring/segment/dma call shapes): median best prediction still differs in 510/528 bytes of the produced segment; native output is silence where the guest produces full-level audio. Root causes: (1) the envelope byte at channel+9 is 0 for every channel at every mix-pass entry — the guest computes gains inside its per-pass setup from state the SDK prep model doesn't read; (2) the mix is fragmented into ~5 per-channel-group passes per tick with prep interleaved — no single complete pre-mix state exists; (3) the guest mixes into an IWRAM staging buffer and emits a stereo pair (rings A+B), the native mixer writes one mono ring-A segment. The design doc's qualification verified layout only, not prep semantics. The interpreted mixer at 0x030054B0 (~43M insns/session, ~¾-speed pacing) remains the known cost. A future fix would need a BOF-specific native mixer replicating the guest's per-channel prep — a new design, not an adapter. Adapter + verify harness from the attempt are in the (unmerged) mixer scratch clone; kill switch was GBARECOMP_BOF1R_NATIVE_MIXER.

---

**BOF-specific native mixer — DONE, A/B byte-exact (2026-12-02, supersedes the adapter route above):** `src/native_mixer.h` replaces the guest mix loop itself at the RAM dispatch seam (hook on 0x030054B0 only; `src/main.cpp` calls `bof1r::mixer::install()` before `run_game`). How the guest actually works (reverse-engineered from the blob + a full instruction trace): the compiled per-channel setup does ALL prep (effective gain in fp, phase in r7, step in r4, wave ptr in r3, next-sample delta in ip, current sample in r6) and falls into the unrolled loop, which is a fixed body plus 48 slot words patched per channel from one of three 6-word templates at ROM 0x03005614 (step-size classes: pair words before each MLA, quad words after; class 0 = step < 1 sample/output with a wrapping 32-bit phase, classes 1/2 = interpolated steps ≥ 1). Each pass mixes 528 samples of ONE channel into the IWRAM staging buffer at 0x030058E0 (in-place 32-bit accumulation) and exits via 0x030055E8 (reload {r2, r3, sp} from the setup's save cell 0x03005600) to the compiled epilogue at 0x030056AC — no call frame is popped. The hook validates the entry state + exact template slots and declines to the interpreter bridge on anything else; it executes the loop natively with the interpreter's own cycle model (instr base + bus access cycles + signed mul early-termination + fetch waits), ticking once per 8-sample iteration so IRQs land on genuine guest states. Kill switch kept: `GBARECOMP_BOF1R_NATIVE_MIXER` = 0 off / verify = predict-only / unset = on. Proof: offline simulation of the loop against a 8.39M-instruction FP trace matched 939/939 title bridges bit-exact (all registers, CPSR flags, per-instruction cycles; the only deviations are a ~55–60-cycle timer/DMA event ~once per pass, which runtime_tick charges itself). Verify mode in-game: thousands of per-pass staging predictions byte-exact (every scored diff traced to compiled code legitimately transforming the staging between passes — segment copy-out / scalar-path segments; diffed passes are exactly those with ≥23K-cycle inter-dispatch gaps vs ≤14K for all perfect passes). End-to-end A/B (hook off vs on, same savestates): state hash + cycle count + audio capture IDENTICAL at every 60-frame checkpoint — title 1800f, Drogen 900f, overworld 900f, battle 900f; screenshots byte-identical. Perf: 4200 title frames interpreted insns 82,029,200 → 0 (0 misses, coverage FULLY_STATIC), same final hash/cycles; the ~¾-speed pacing cost is gone. NOT in v0.3 (tagged before this landed); rides the next release. Gemini Windows playtest of the next package is the remaining real-hardware check (audio listen + pacing).

---

**Shared board + Recomp Menu assignment (2026-12-03):** agent-docs/BOARD.md is the shared board for ALL agents in this repo — read it with this file; whoever changes progress updates it in the same push (10% steps, no renumbering, backlog separate). The Recomp Menu (#5) is assigned to DOTS, building from the user's spec at agent-docs/RECOMP_MENU_SPEC.md (game's own menu boxes, R2 hold FF, L2 menu at 50% opacity, game's own menu sounds, widescreen + FF toggles); RECOMP_MENU.md remains the framework-prototype inventory. The UI/HUD/menu-graphics extraction the spec requires has not been done yet and no extracted assets are in the repo.

**Board expanded (2026-12-03):** agent-docs/BOARD.md now carries the whole roadmap, milestones, release history, headline technical state, known opens and standing rules — DOTS manages and coordinates it (user decision). Keep BOARD.md current in the same push as any progress change; PROJECT_MEMORY.md remains the deep record.

**Board semantics (user, 2026-12-03):** the BOARD.md numbers are TASK numbers (work order), separate from build/release numbers — releases keep their own versions. Tasks generally depend on the previous tasks being complete; the user may assign one early/in parallel (Dots is on task 5, the Recomp Menu, now).

**Widescreen title + menus — DONE (v0.4, 2026-12-03):** new src/menu_view.h, wired from field_view after the battle branch. The title/menu screens draw a fixed 240x160 picture and load nothing beyond it (menu art map cols 30-31 are filler 0x3FF), so there is no wider scene to reveal — the margins continue the screens' own art with the battle-fallback mirror technique. Menu family (pause menu + all sub-screens, file select, file list — one shared screen system, exact IO signature: Mode 0, BG0-3 on, BG cnts 0x0008/0x0108/0x020A/0x0306): BG3 dragon-emblem art mirror-continued (edge tile columns outward, h-flip toggled); BG0/1/2 margins get the layers' own transparent blank entry 0x0140 so no wrapped text ghosts in. Flame title (DISPCNT 0x1100 BG0 / 0x1200 BG1 + the title_boot IWRAM phase markers): flame art mirror-continued. Detection re-proved every frame; kill switches GBARECOMP_BOF1R_MENU_WIDE=0 / GBARECOMP_BOF1R_TITLE_WIDE=0 restore the pillarbox exactly. VERIFIED: centre 0 px vs native on title, file select and all 9 menu screens; margins 100% non-black on menus, title W 90.5% / E 92.3% (the rest is the art's own black sky); drogen_field + battle 0 px; kill-switch-off 0 px vs main; MinGW clean. The 322-540 seam column-jump readings on menus are the window's OWN bright border column at native x=0 — the same jump exists inside native at x=1 with identical values, and black margins read HIGHER; title seam is 0/0. Package v0.4.0 built, check-release verified, smoke run FROM the package 0 px full-frame vs the rehearsal captures. KNOWN PRE-EXISTING (not a #4 regression): the menu-walking verify route bridges sibling PCs 0x08068D78 (x81-83) and 0x08068D94 (x2) in the save-menu region — the UNMODIFIED main build shows the same profile (NOT_STATIC) on the identical route; 0x08068A5A stays at 0 everywhere. Declaring those siblings in game.toml is a candidate future fix build; not done here.

**Title-wide pop-in fix (2026-12-03, post-v0.4 clip audit):** independent frame-by-frame analysis of the v0.4 evidence clip found the wide title margins were pure black for the settled title's first ~42 frames and for the whole ~48-frame fade-out to file select, while the title picture was fully visible — the margins popped in and out around the settled phase (clip frames 0-6 and 15-22). Cause: title_signature gated on IWRAM byte 0x0858 (the game holds it set through the title's palette fade-in tail) and on the phase bytes, which switch to the file-select loader the moment Start is pressed. Fix (src/menu_view.h only): 0x0858 dropped from the title signature; new title_hold keeps the title latch through the fade-out while the live DISPCNT/art-BG config still matches AND the art map in VRAM is byte-identical to the latched copy (per-layer copies: the BG0/BG1 maps are two different flame frames, NOT byte copies — an earlier comment claiming otherwise was corrected). Verified on the rehearsal build: margins on from the first settled frame (91.0% at 0x0858=1) and through the fade until the flame art itself reaches black (final ~4 frames, where the centre's own edge columns measure 4.7%/2.9% non-black — faithful, not a drop); full verify rig centres 0 px vs off/native on every screen and menu/field/battle stills 0 px vs the v0.4 build; MinGW syntax clean; clip regenerated at ~/workspace/bof1r-v040-fix-evidence/ (title centres 0 px vs the original clip on every frame). Also settled by measurement: the menu seam step at the box border is the art's own edge contrast (wide 107/171 vs the native frame's own first-column step 114/185) — not a defect. This fix is on main AFTER the v0.4 notes were prepared; if the user tags v0.4 from a HEAD that includes this commit, the fix ships in v0.4.

## Recomp Menu (milestone #5, independent of #4)
- The overlay draws from the installed Improved USA ROM's menu frame,
  highlight strip, font, and sound sequences; assets are not distributed
  separately. [Controls and validation](RECOMP_MENU.md).
- Verified Linux real-ROM pause, controller and keyboard, two settings,
  stock panel blend, and both audio paths. The Windows x64 executable
  cross-links; native Windows controller/audio QA remains outstanding.

### Three-region Omni preview

See [Omni QA](OMNI_QA.md) for routing, save boundaries, and the test matrix. Cross-region switches restart into the corresponding game, not a translation of the current ROM. Preserve per-region saves and leave the original game files untouched. Do not claim full Improved parity for Europe or Japan.

**Task 3.8 — field frontier mask fix DONE (2026-12-03, Muse).** The
grass sliver (Drogen/overworld east coast), the Camlan courtyard right
black bar + 22px pillarbox snapping, and the Drogen interior dark bar
all shared one cause: the widescreen view samples tile columns past
the game's streamed edge (the game streams ~16px past the viewport;
the 284-wide view reaches 22px), where the layer ring still holds
stale tiles from the other side of the map (or zeros). Fixed in
src/field_view.h ONLY — zero framework edits, the earlier claim held:
- qualify() now clamps the sampled width per side to
  min(extra, 16) when the fix is on, so unstreamed columns can no
  longer veto a side (Camlan's east margin stays open through the
  dialog scene; the 6-frame drop debounce is unchanged).
- A read-only frontier tilemap provider is installed while in field
  (gba::g_ws_tilemap_provider + publish_read_only_wide_bg_providers,
  g_ws_authored_margin_layers = 1, latch rebuilt every frame from
  live state before render, dropped outside field / in battle /
  in menus; the provider replicates the WINOUT gate because with
  authored margins it is the only window gate in the margins).
  Per layer, judged on the live ring: non-512-wide layers keep the
  vanilla wrapped entry; sparse layers (<60% window density) keep
  the streamed band and report frontier columns unavailable
  (transparent); dense layers keep non-empty band cells, and a
  frontier cell — or an empty band cell with only empties between
  it and the frontier — mirror-continues from that row's last
  streamed column with hflip toggled; an isolated empty band cell
  with real content beyond it keeps the wrapped entry (genuine
  transparency). Kill switch for the whole task:
  GBARECOMP_BOF1R_FIELD_FRONTIER=0 restores the exact pre-3.8
  behaviour (verified: kill-switch run reproduces the baseline
  measurements number for number).
- Two traps found by measurement, do not reintroduce: (1) with
  sub-tile scroll the window's first tile straddles the west margin
  (win_col == 0 in the margin) — it is the genuine tile and must
  KeepWrapped; vetoing it blacked a 6px run at x=16..21 on
  westward scroll frames. (2) A frontier veto in qualify() alone
  was already proven worse in 3.7; the provider is what makes the
  opened margin render real ground instead of ring garbage.
- Measured on Gemini's repro states (before → after): overworld
  coast eastward walk far-right-6 green ratio 1.00 → 0.00, black
  columns 10 → 0, at-rest black 6 → 0; Camlan walk black 10 → 0,
  courtyard dialog + north-east black 22 → 0 with the dialog centre
  pixel-identical; Drogen interior (free state) far-right mean
  (16,16,16) → real interior art; 200-frame eastward walk still
  0 black-margin frames (3.7 flash fix intact) and its worst right
  margin black ratio 0.455 → 0.0. Regression stills (title, file
  select, 7 of 8 menus, battle) pixel-identical to main; field
  stills differ only inside the two margins. Coverage FULLY_STATIC,
  0 misses on the standard walk; MinGW syntax pass clean.
- One interior (Drogen, state_drogen_interior) keeps its closed
  east side in both builds by design: its streamed band itself is
  void there, so the side never qualifies — not the frontier bug.

**Task 4.2 — v0.4-staged feedback round DONE (2026-12-03, Muse).**
Triaged Gemini's two staged packages (3e3c354 unified + ccc4e05;
both reports target ccc4e05, verdict PASS_WITH_MINOR_VISUAL_
FINDINGS) against main 71bfd3c: the combined 21-item list plus
audit IDs T4-01..04 and T5-01..03.
- Already fixed in df9e2b0, re-verified in current code: items
  1, 2, 3 (in effect — Dots' Omni rewrite kept the protections,
  in places with a different shape: plain cp instead of mv,
  fail-closed stale-CMakeCache exit), 4, 5, 7 (all six game.toml
  entries), 16, 17, 18a, 18b, 18e, 18f, 18g, 21. Item 15 / T5-03
  (release notes) was also already covered; the menu bullet still
  doesn't name the toggles or L2/R2 controls.
- Rejected again (reasons recorded in the df9e2b0 entry above):
  18c, 18d, 20. Item 10 is task 3.8 (done); item 11 is task 4.5;
  item 19's remainder (per-side drop_frames, pending_frames reset,
  win_cache) deferred again — measurement-tuned optimisation, no
  repro. Still open and Dots-owned, classified only: item 13 (XP
  patch lacks a rom.size() bounds guard; SHA-1 gated), item 14 /
  T5-01 (recomp-menu patch defaults focused=true with no
  SDL_WINDOW_INPUT_FOCUS gate), T5-02 (paused-field widescreen
  Off→On hysteresis in the framework runtime).
- Fixed now (src/menu_view.h, src/field_view.h, src/battle_view.h):
  T4-01 menu refresh() io bounds guard; T4-03 latch hygiene (menu
  unlatch on battle entry; field drop state reset on menu entry);
  T4-02 menu/battle re-assert publish_read_only_wide_bg_providers
  on latch and clear it inside their ownership guards, matching
  field_view; T4-04 mirror_entry origin uses the live scroll_x
  parameter (was the latch-time scroll; identical when scroll is
  0); item 12 — title_signature() gains an intro branch (phase 0,
  subphase >= 3) gated on the title scene's input pointer at
  IWRAM 0x16FC == 0x08003301, so the title is wide from its first
  visible frames instead of snapping at the settled latch. The
  settled acceptance is unchanged.
- Framework fact worth knowing: GBARECOMP_ORDERED_SCANLINE_
  EXPERIMENT is OFF in this build, so the published read-only
  state does not change rendering today; the publish/clear calls
  keep menu and battle consistent with field so the Ordered fast
  path can engage if the experiment is ever enabled. The guards
  and latch hygiene are the substantive fixes.
- Verified: rehearsal builds of 71bfd3c and the patched tree both
  FULLY_STATIC, 0 misses, 0 interpreted insns on the standard
  walk (ROM SHA bd6d17d5...). Natural-route rig (bof1r-wide4
  verify.py): patched vs baseline 0 px on all 19 captures; menu
  margins 0 px vs the v0.4-verified stills; title/file select
  0 px total. The state-loaded fb2 walk's margins are timing
  artifacts (baseline leaves them black there; patched fills the
  menu/battle ones) — its centres are 0 px on all 15 captures and
  are the reliable signal from that rig. Intro capture at 284w:
  margins engage at f990 (baseline: f1500) with the settled
  title's own non-black fractions (0.858/0.766 alternating), the
  centre is 0 px vs the 240-wide run on every frame f0..f1650,
  and f1500+ is pixel-identical to baseline. 3.8's frontier code
  is untouched; walk field captures 0 px. MinGW syntax pass clean.
- v0.4 was published (tag at ccff7db) while this round ran; these
  fixes stage on main for the next release per the staging
  policy. One release-notes bullet added (title intro).

**Task 4.5 — widescreen scripted battle scenes DONE (2026-12-03,
Muse).** The 23 scripted-only looks (85..107) now identify and
engage their authored margins. Design: identification by byte,
NOT the call-site wiring the board anticipated — three facts
make it sound: (1) the 23 scripted bytes are pairwise distinct;
(2) they are DISJOINT from all 78 bytes used by the 7,887-entry
pair table (verified by full scan: 0 pair entries carry a
scripted byte, so the scan can never touch a random battle);
(3) the live scene record +0xAB carries the script byte for
scripted battles exactly as for random ones (probe: mid/byte/
hash stable from the first identify-window frame). identify()
in src/battle_view.h gains a fall-through after the pair path:
pair miss OR pair-hash mismatch -> byte scan of the new
kScriptedByte/kScriptedLook table -> the SAME centre-hash proof
-> engage. The 87/107 centre-hash collision (0-based looks
87/107 = bytes 25/102, both zone 17, shared hash
0x0F5BE0967E2C3372) cannot mis-paint: the byte selects, the
hash only confirms — a byte-25 battle is never tested against
look 107. Full scan also confirms ZERO scripted<->mapped hash
collisions. Kill switch GBARECOMP_BOF1R_BATTLE_SCRIPTED=0
restores the old identify() exactly (the pair path is byte-for-
byte the old logic); BATTLE_AUTHORED=0 disables the scan too.
battle_looks_data.h regenerated by the extended
gen_battle_looks.py (scripted table emitted from the manifest's
n_pairs==0 entries, with distinctness asserts): the header diff
is purely additive (16 lines), the generator's wide-PNG gate
passed 193/193, and the repo generator reproduces the shipped
header byte-identically.
- Measured (battle-arg-override-triggered live battles from the
  field spot, one per scripted byte, patched rehearsal build;
  artifacts in ~/workspace/bof1r-45/sweep_out/): all 23 battles'
  live centre hashes match their scripted looks — ground
  identity proven for every scene. 18 of 23 ENGAGE and are
  pixel-proven: screenshot margins == the look's shipped
  entries rendered with the LIVE tiles+palette at 0/7,040 px,
  and == the approved wide PNG at 0 px for 17 of them (byte
  102's battle ran a brighter ambient palette phase than the
  static PNG — bank 3 measured brighter across the board, the
  trace #9 cycle; its margins match the live-palette render at
  0 px, the authoritative check). SCRIPTED=0 on/off frame
  compares (bytes 2/25/102): centre 0 px, margins revert to
  mirror. Control byte 4 (pair path): on/off frames
  pixel-identical — the pair path is untouched.
- 5 scenes do NOT engage — bytes 81, 87, 90, 91, 93 (looks
  98, 101, 103, 104, 105): their grounds are sparse (window
  fill 470/67/46/65/174 of 600 vs the latch's 540 bar in
  ground_signature()), so the battle latch itself never
  engages — a pre-existing battle-detection gate that applies
  to ANY sparse battle, scripted or not; these battles' margins
  come from the field/frontier path in both builds, exactly as
  before this task. Proven untouched: BATTLE_AUTHORED=0 and
  SCRIPTED=0 runs are pixel-identical to the patched run for
  bytes 81/91/93. Byte 91's flagged host-tile risk (tiles
  817-847) did NOT materialize — its centre hash matches live;
  the fill gate is its only blocker. Relaxing the fill gate is
  a separate battle-detection change (it guards menus/sparse
  overlays), NOT done here; it is the recorded blocker if
  these 5 are ever to engage.
- Coverage: the fb2 standard walk on the patched build is
  FULLY_STATIC, 0 misses, 0 interpreted insns. Syntax pass
  with the project's exact flags clean. One release-notes
  bullet added (scripted battles widescreen).

## v0.4.2 QA Part 2 package round (Muse, 2026-12-03)

Package verdict was PASS_WITH_NEW_COLD_CACHE_FINDINGS. The PASS
sections (4.2 title intro, 3.8 frontier scenes, 4.5 scripted
battles, JP omni profile) needed no action. Three code findings,
all verified real against main and all fixed in this push:

- game.toml: 7 field-menu thumb PCs that bridged on a cold heal
  cache are now declared [[extra_func]]: 0x08066C34, 0x08066C3E,
  0x08068E10, 0x08068E30, 0x08068E34, 0x08068E3C (Item -> Rare,
  incl. the jump-table cluster) and 0x08063B60 (Gear/Info). QA on
  the fixed build with the heal cache deleted: Item -> Rare
  (open, DOWN, A inside Rare), Gear and Info character/detail
  screens all run FULLY_STATIC — 0 dispatch misses, 0 interpreted
  insns, 0 healed (package baseline: 6 misses / 17,089 insns for
  Rare, 1 miss / 22,691 insns for Gear/Info). Caveat: the QA
  save's Rare list was empty; the PCs are compiled into the
  dispatch table (verified in the generated symbol map), so any
  dispatch to them is native by construction.
- src/field_view.h: the four window-edge presence checks now
  mask the tile index ((entry & 0x3FFu) != 0) like the
  mirror-source checks already did, so a tile-0 entry carrying
  flip/palette bits is no longer read as present. A/B pixel QA
  (same interior state, baseline vs fixed build, 80 walk frames
  + rest): margins identical everywhere; the only differing
  pixels were a transient NPC sprite phase at the left edge in
  2 frames. The package's saved 3.8 states no longer load on the
  current program identity, so the coast scene was not re-run;
  nonzero entries take the identical code path as before.
- src/main.cpp: the default coverage / miss-frag log filenames
  now use the regional profile's game code (ABFE USA, ABFP
  Europe, ABFJ Japan, selected by BOF1R_REGIONAL_PROFILE)
  instead of always ABFE. Verified at preprocessor level for
  all three profiles.

Build note: the launcher script's framework patch list has 9
patches; any older 5-patch rehearsal copy is stale (the build
fails without gbarecomp-bof1r-omni-language: RunOptions has no
bof1r_version member).

## v0.4.2 QA Part 4 package round (Muse, 2026-12-03)

Package verdict was PASS_WITH_DEFECTS (deep playtest on main 36d5c6a).
Claim commit cbff4c1d; fixes staged as ready-for-review PR #15
(branch `muse/bof1r-v042-qa-part4`, head 27cd516c) against main
e272cf45 — the three touched files were unchanged between claim and
PR base, so the branch applies cleanly. No roadmap % moved (package
round), so no milestones.json change.

- BUG-DEEP-01 (P2, live visual bug) — Drogen North / Camlon
  interior right black bar, FIXED in src/field_view.h. Walking north
  past the Elder's House showed Rblk=22 at 284w / 24 at 288w,
  100% black, full-height, with FIELD_FRONTIER=1; ff=0 restored the
  east stone wall. Root cause, instrumented (per-layer pct/win,
  5,450 log lines): the qualify() "torn" veto closed a side whenever
  ANY layer's strip was part-filled (10-60%) and >20pts emptier than
  its window — even while another layer was fully loaded in the same
  strip (e.g. layer 2 at 50% torn while layer 3 sat at 85-100%
  full). At a map edge one ground layer is patchy (wall + void)
  while another is fully loaded, so the side stayed boxed although
  the margin itself is covered — and the 3.8 frontier provider
  already mirror-continues a patchy dense layer's unstreamed
  columns, so opening shows real ground, not a ragged edge. Fix:
  the veto is gone; a side opens when any enabled 512-wide layer's
  strip is >= 60%. A single half-loaded ground layer still cannot
  open a side on its own (it never reaches 60%). Gemini's Part 5
  lead (margin compared against the full 240px window,
  field_view.h:186-189) was verified as a correct reading but
  proved INSUFFICIENT alone — instrumentation showed no width in
  {8,16,32,48} opens the side through the whole repro span — so
  the 3-line fix was NOT shipped; the veto removal is the fix.
  Pixel-measured A/B: 284w ff=1 Rblk 22 -> 0; 288w ff=1 Rblk 24 ->
  0; 284w ff=0 Rblk 22 -> 0. Lblk=0 throughout; non-bar frames
  pixel-identical. Regressions: overworld east-coast walk 0
  black-margin frames on both builds, all 67 steps
  pixel-identical; Drogen interior at rest and fresh boot 900f
  identical SHAs; MinGW syntax check exit 0. Gaps: the Camlan
  exterior regression run was not reached in the Linux rig (route
  not found; v037 Camlan states unloadable — ROM SHA mismatch),
  and the Camlon interior bar was not directly reproduced (same
  mechanism, flagged not claimed). Corroboration: Gemini's Part 6
  live in-engine run of this fix measured Drogen North 22 -> 0 px
  and Camlon courtyard 22 -> 0 px at 284w/288w, no regressions.
- P4-01 (P1) — macOS Terminal SIGHUP race on language switch,
  FIXED in src/main.cpp (POSIX branch only; Windows untouched).
  RestartWithLanguage() used posix_spawn() + immediate exit; on
  macOS BOF1R-game is the Terminal PTY session leader, so exiting
  delivered SIGHUP to the freshly spawned launcher. Fix: execv()
  (with fflush first) — the launcher re-execs the game, so the
  session never ends. Evidence: full Linux build exit 0 (pristine
  framework c1a5fda + all 9 patches); PTY session-leader harness
  reproduced the bug on old code (launcher killed by SIGHUP before
  writing a log line) and confirmed new code (launcher runs, same
  PID, correct --language fr / --language en --region eu args,
  alive after 2s). Caveat: macOS behaviour itself is NOT testable
  from Linux (no Mac on the team) — Gemini/macOS QA must confirm
  the language switch on a real Mac Terminal launch. Real-game
  restart path not run end-to-end (no ROM in the Linux rig).
- game.toml: 17 USA cold-cache thumb PCs added [[extra_func]]
  (Part 2 style): 15 on the overworld -> battle-entry transition
  near Camlan (0x08046894, 0x080468AE, 0x080468C6, 0x08046978,
  0x08046CAC, 0x0804731C, 0x08047508, 0x08047514, 0x0804751A,
  0x08047526, 0x08047530, 0x080475B4, 0x080475D2, 0x080475EE,
  0x080475F0) + 2 in the Camlon Castle interior from the Part 5
  supplement (0x08026D6C, 0x08026DC0). All 17 verified as real
  recompiled functions in codegen (symbol_map + bodies; the two
  1-insn functions are genuine fall-through tails). Cold-cache QA:
  Route A (overworld -> Camlan, 5 battle entries) and Route B
  (10-step deep-interior walk) — 0 misses / 0 interpreted / 0
  healed on both routes, FULLY_STATIC, heal cache genuinely cold
  (warm_loaded=0). Caveat: per-PC execution was not traced (no
  per-function call counts in the TCP protocol); evidence is
  codegen-static + 0 misses across the routes.
- Already fixed on main — verified, no action: P4-04
  field_view.h & 0x3FFu mask (309/314/337/342); ABFE/ABFP/ABFJ
  log filenames in main.cpp:281-295 (both Part 2, 2e7d6120);
  BUG-DEEP-02 JP SHA-1 — correct 30395f34... in the omni-language
  patch, profiles/jp.toml, prepare-region.py; zero repo hits for
  the wrong a00e4d88... hash; rebuilt framework runtime.cpp:1627
  carries the correct SHA.
- P4-02 — CLASSIFIED TO DOTS (omni-language patch, not edited):
  EU locale injection hard-aborts silently on zeroed/trailerless
  SRAM (patch:38/41/43 — only all-0xFF counts as empty; all-0x00
  or trailerless saves hit return 1 with a stderr-only message,
  and the launcher chains surface no stderr dialog, so the game
  silently vanishes on EU launch). Fix direction: accept all-0x00
  as empty; fail soft or show a dialog.
- P4-05 — CLASSIFIED TO DOTS (report-only): EU/JP parity —
  codegen_shards=96 vs 16 USA, 0 jump tables/extra_funcs vs 9/54
  in game.toml (matches the 49 JP boot->menu cold misses), native
  mixer disabled for EU/JP (main.cpp:373-374), Deis recruitment
  unported (zero "Deis" mentions anywhere; only Gobi ported,
  prepare-region.py:102-115). NOT verifiable: the "~141K bytes
  unported" figure and the "Deis lv17/58000 XP" detail (no such
  numbers in the repo/board/docs).

### Task 5.1 pre-flight: four controller traps (P4-03 — record, do NOT fix here)

host_window.cpp is framework code (mstan/gbarecomp c1a5fda + repo
patches), not in this repo — 5.1 fixes there land via
patches/gbarecomp-bof1r-recomp-menu.patch, not direct edits.
Patched-framework line numbers below are from a clean c1a5fda +
all 9 patches build; unpatched-framework numbers in parentheses.

1. 10-button-only pad map, no stick-to-D-pad in gameplay.
   host_window.cpp (~3702-3714 patched; 3484-3504 unpatched) maps
   exactly 10 SDL buttons to the 10 GBA KEYINPUT bits (A/B/Back/
   Start/D-pad x4/shoulders) with no binding table and no
   left-stick-to-D-pad fallback. Note: the left stick DOES drive
   the Recomp Menu UI itself (runtime_ui_stick_x/y), but not
   gameplay D-pad. 5.1 must add a stick deadzone fallback + a
   binding table before remapping can cover all 6 required
   controllers.
2. Button-label inversion on Switch controllers. SDL2 defaults
   SDL_HINT_GAMECONTROLLER_USE_BUTTON_LABELS=1 (installed SDL2
   headers, SDL_hints.h: "The default value is 1"), so Switch A/B
   and X/Y are reported by label, inverted vs Xbox/PS positional
   layout. No SDL_SetHint for it exists anywhere in the framework.
   5.1 must set the hint to 0 before SDL_Init for uniform
   positional defaults.
3. First-controller-wins, no fallback.
   open_first_game_controller() (~628-633 patched) takes the first
   index where SDL_IsGameController(i) is true;
   open_game_controller() refuses when one is already attached,
   and SDL_CONTROLLERDEVICEADDED only opens a controller when none
   is attached (~3497-3498 patched). A virtual/ghost HID device
   that SDL accepts at index 0 therefore blocks a real controller
   at index 1. 5.1 must re-scan / allow selecting among attached
   controllers. (Audit wording "locks onto index 0" is imprecise
   — it is first-accepted-wins, not a hardcoded 0.)
4. L2/R2 host-priority + Space fast-forward collision. L2
   (TRIGGERLEFT) toggles the Recomp Menu (recomp-menu.patch:
   396-408) and R2 (TRIGGERRIGHT, assist_pad[1]) is hardcoded
   fast-forward, both outside the GBA map with no host-priority
   guard: remapping a GBA button onto either would double-fire.
   Rewind has the guard pattern to copy — pad exclusion for
   TRIGGERLEFT (patch ~478-481) plus a blocked_rewind latch
   (patch ~483-484) — but fast-forward has neither: only an
   instantaneous ev.fast_forward = false while the menu is
   engaged (patch ~485), and no blocked_fast_forward latch exists
   anywhere in the repo (grep: zero hits). Consequence: closing
   the menu with Space (config.ini assist_fast_key = 44 =
   SDL_SCANCODE_SPACE, SDL_scancode.h:96) while Space is still
   held immediately engages fast-forward on the next pump. 5.1
   must add blocked_fast_forward alongside blocked_keys/
   blocked_rewind, and a host-priority guard so a remapped GBA
   button cannot double-fire L2/R2 (cf. DWG2Recomp
   input_config.h:78 — external reference, not verified in this
   repo). Also decide root vs per-profile binding storage (ties
   into P3-08: profile rebuilds overwrite config.ini).

### Other Part 4 triage notes

- Part 5 item #5 (known, NOT fixed here): the battle
  ground-fill gate still blocks scripted scenes 98/101/103/104/
  105 (deliberately not folded into 4.5) plus a horizontal-shake
  sliver. Recorded; gate redesign is out of scope for this
  package unless trivially safe.
- Queue after Part 4: Part 5 remainder CLOSED by Muse (claim 092fa262; close-out in the same push as the board row update) — see Part 5 entry below. Part 6 CLOSED by Muse as PR #17 (claim 010a9bcf; Ready for merge — see Part 6 entry below). Part 5 items #1 (JP Recomp Menu glyph) and #4 (POSIX FAT32 gap in omni-update.py) are Dots' — left alone; Part 6 items UPD-04 + GLYPH-01 likewise classified to Dots, left alone.
- Part 5 remainder close-out (Muse): #2 BUG-DEEP-01 lead superseded by Part 4's real torn-veto fix (PR #15); #3 2 Camlon PCs added in Part 4's game.toml change. #1 JP glyph verified STILL LIVE on main: label source is こうしんをチェック (omni-language patch), glyph_index(region==2) maps ェ (U+30A7) to glyph 0xAF, Gemini screenshot shows チュック — Dots'. #4 POSIX FAT/exFAT gap ALREADY FIXED on main: publish_activation_file() in scripts/omni-update.py now falls back to a non-clobbering rename (renameat2 on Linux, renamex_np on macOS) for EPERM/EOPNOTSUPP/ENOSYS; the audit's "rejects all non-Windows fallbacks" no longer holds (most plausibly Dots' Part 3 PR #12 updater work). Caveat: errno tuple has no EXDEV — cross-device link is not the activation scenario (same tree), and ENOTSUP equals EOPNOTSUPP on Linux/macOS. #5 gate recorded above as a deliberate non-fix. This package verified Part 2's fixes 100% on Windows (FULLY_STATIC, 0/0/0 on all three menu routes).
- Round process notes: Group A's first attempt stopped on a
  transient git fetch exit 128; no risk notice recurred on retry
  and HTTPS clone/fetch worked throughout (coordinator verified
  the same). One OOM-kill on a concurrent -j4 build; -j2
  completed clean. /tmp was wiped mid-round; evidence lives under
  ~/workspace/bof1r-part4-field/, ~/workspace/bof1r-part4-gametoml/,
  ~/workspace/bof1r-part4-triage/. Save-state reuse note: the
  playtest-handoff states carry the pre-XP-correction ROM SHA
  (9344dcd2...) in their headers while the current runtime's
  effective ROM SHA is bd6d17d5... (bof1r_xp::correct() mutates
  the ROM in memory), so they refuse to load unmodified — patch
  only the 40-byte SHA field at offset 8 in copies (originals
  untouched; no body checksum, only the header gate + structural
  checks).

## v0.4.2 QA Part 6 package round (Muse, 2026-12-03)

Claim 010a9bcf (base d3cb008). Package bof1r-cbff4c1-qa-part6-2026-12-03
(tested build cbff4c1). Fixes in PR #17 (branch
`muse/bof1r-v042-qa-part6`, rebased onto main 50a9bd8), board row Ready
for merge. No roadmap % moved (package round).

- UPD-01 (P2) FIXED in src/main.cpp: ClearIfDefault now uses
  `std::string(game_code)` for the coverage/miss-frag log paths, the
  same expression SetDefaultEnv uses 90 lines above. The hardcoded
  ABFE meant a language switch out of EU/JP never cleared the vars,
  so the restarted process inherited the old regional profile's
  logs/ paths. game_code is in scope (same function, main()).
- UPD-02 (P1) FIXED in src/update_check.h: VersionNumber returns -1
  when trailing characters remain after the parsed parts, so
  `v0.0-omni-preview` and `v0.4-rc1` no longer parse as 0 / 4000
  (harness-proven old behaviour: 0 and 4000). macOS now maps to
  `macos-universal` instead of `linux`: previously a macOS build
  queried the Linux ZIP and could be offered it. The mapping is
  deliberately fail-closed — package-release.py names the macOS asset
  BOF1R-<tag>-macos-universal.zip (no -x86_64 suffix) and it carries
  no BOF1R.exe for the helper swap, so ParseLatest matches nothing
  on macOS and the C++ updater stays silent there; Omni
  (scripts/omni-update.py) owns macOS updates. Comment in the code
  records this so a future agent does not "fix" the suffix.
- UPD-03 (P1) FIXED in src/update_check.h: ApplyUpdate retries the
  Windows BOF1R.exe copy up to 10x with 100ms sleeps (AV/teardown
  lock after the game exits); stale BOF1R-update.exe is removed at
  the start of RunStartupCheck (best-effort, always safe — the
  running executable is BOF1R.exe, never the helper); stage_root is
  removed on all three helper-launch failure paths (helper copy,
  CreateProcessW, fork); the expected zip hash is folded to
  lowercase before comparing against lowercase HexDigest(). NOT
  done: verifying extracted files against the inner SHA256SUMS.txt
  (bigger change, needs design).
- UPD-05 (P3) FIXED in scripts/prepare-assets.py: the patched-ROM /
  BIOS write now uses prepare-region.py's atomic pattern (open 'xb'
  + FileExistsError with is_symlink / st_size / content check)
  instead of target.exists() + unbounded read_bytes(); CLI arg-count
  errors now exit cleanly (TypeError added to the except tuple)
  instead of an uncaught traceback. Ownership call: release-pipeline
  script (packaged by package-release.py); the launcher only invokes
  it. End-to-end verified with hash-verified ROM/BIOS/patch: fresh
  write, idempotent re-run, mismatch rejection, symlink rejection,
  clean arg-count error (5/5).
- JP cold-cache: all 110 miss PCs from the Part 6 JP playtest added
  as [[extra_func]] thumb entries in profiles/jp.toml (exact set
  match vs the playtest JSON). They live THERE, not in the root
  game.toml: the root file is the USA (ABFE) profile and these JP
  (ABFJ) addresses are different code in the USA ROM; the JP build
  reads profiles/jp.toml as its game.toml (ps1 copies it to the
  profile dir; setup-linux.sh passes the profile game.toml to
  cache-codegen). Correction to the task brief: the 13-miss boot
  baseline was NOT in any game.toml on main (verified by grep), so
  all 110 were added, including the 13. No JP ROM on this VM, so
  live cold-cache QA (0 misses / 0 interpreted on Title -> Burning
  Drogen) needs Gemini's next JP run.
- UPD-04 — CLASSIFIED TO DOTS (omni-update.py, Part 3 PR #12
  territory; not edited): verified live on main — check()'s except
  block never removes `staged` (MAX_ZIP = 1.25 GB leak on download /
  checksum / stage / receipt failure); activate() failure leaves
  the `activate-<tag>-XXXXXX/` dir and writes no failure marker, so
  every launch re-extracts and re-runs the failing build.
- GLYPH-01 — CLASSIFIED TO DOTS (omni-language patch; not edited):
  verified live on main — glyph_index(region==2) reuses the
  hiragana kana string via `c - 0x60`, but JP ROM small katakana are
  ordered ヮァィゥェォ (0xAB..0xB0), not ァィゥェォヮ like hiragana, so all 6
  rotate by 1 slot (visible: check-for-update renders
  こうしんをチゥック); ヴ (U+30F4) maps to U+3094, not in the string,
  so -1 (blank). The audit's 2-line fix is recorded in the package
  prompt; Dots owns the patch.
- NO ACTION: Part 6 corroborated the Part 4 field_view.h fix live
  (Drogen North 22->0, Camlon 22->0) — already handled by merged
  PR #15. Task 7 parity tables verified 100% byte-for-byte — no
  action; the listed parity additions are Dots' Task 7 territory.
  USA task-2 miss PCs (0x08026D6C, 0x08026DC0) are already in merged
  PR #15; no new USA PCs in this package.
- Verification: VersionNumber harness 14/14 pass (Linux g++);
  MinGW cross-compile syntax check of update_check.h (Windows
  branches) pass; __APPLE__ branch syntax check pass; full 9-patch
  rehearsal build on the branch tree (framework pin c1a5fda +
  all 9 patches; CLI codegen clean; game builds 100%, 0 errors;
  68 MB exe runs headless 20 s, title run FULLY_STATIC 0 misses /
  0 interpreted on a cold cache). Rehearsal script quirk, not a
  code failure: run_v042p6_rehearsal.sh checks for $PROJ/BOF1R but
  the build outputs BOF1R.exe (same in the Part 4 script's dir);
  the exe itself is the pass evidence. Save this: the check should
  look for BOF1R.exe. Evidence dirs: ~/workspace/bof1r-part6-work/
  (branch), /tmp/p6qa/ (harness + logs — ephemeral), ~/rehearsals/
  run_v042p6_rehearsal.sh + rv042p6/ (build outputs).
- Outstanding platform coverage: live JP cold-cache QA (above);
  real-Windows AV-retry + real-Mac update-silence confirmation
  (MinGW/Linux checks only); inner-SHA256SUMS verification (above).

## Task 5.1 controller remapping — staged in PR (Muse, 2026-12-03)

Staged as [PR #19](https://github.com/Adeelshah001/bof1-Recomp/pull/19) (branch `task-5.1-controller-remapping`), Ready for merge. Dots merges at his chime; task stays active at 90 until it lands.

What it adds: a Controls page in the Recomp Menu — pick a GBA button, press A, then press the controller button, trigger or stick direction to bind it. Bindings persist in keybinds.ini [pad1] (assist encoding, same as the Assist pads) and survive relaunch; Reset defaults restores the stock mapping. Menu navigation always uses the stock buttons. Delivered as patches/gbarecomp-bof1r-input-remap.patch (10th framework patch) + one-line registrations in scripts/package-release.py and start_bof1r_recomp.ps1 + docs (agent-docs/RECOMP_MENU.md, docs/player-setup.txt, docs/release-notes.md).

Four Part 4 P4-03 controller traps, all handled in the patch:
1. Stick-to-D-pad: binding table + left-stick deadzone fallback for D-pad directions still on their default D-pad button (explicit remap/unbind disables that direction's fallback).
2. Switch label inversion: SDL_HINT_GAMECONTROLLER_USE_BUTTON_LABELS=0 set before the controller subsystem init, so Switch A/B/X/Y report positionally like Xbox/PS.
3. First-controller-wins: a pad that has never produced input is treated as a possible ghost device — plugging a real pad in later hands it the slot (close + open on CONTROLLERDEVICEADDED). At launch the first accepted pad still wins; unplug/replug the real pad if a virtual device grabbed the slot.
4. L2/R2 host-priority + Space collision: guest poll skips bindings equal to the Assist pads; capture refuses both host triggers; new blocked_fast_forward latch mirrors blocked_rewind (Space held while closing the menu no longer engages fast-forward on the next pump).

Verification: base rehearsal build (9 patches) + final rehearsal build (10 patches) on current main, both clean; fb2 standard walk A/B on both builds: 0 px differ on all 15 captures, FULLY_STATIC / 0 misses / 0 interpreted on both (identical step/cycle counters). File-identity check: final tree's patched framework files byte-identical to the previous round's rig-verified copies except the trap additions (host_window.cpp 82 diff lines, menu header 1 field, host_window.h identical), so the interactive rig results carry over (capture button + stick axis, persistence, guest effect, Reset defaults, LT pre-emption). Patch adds no platform-specific APIs; Linux C++20 syntax check clean. Rehearsal-script fix (same round): the scripts' "EXE NOT IN ROOT" check was stale — the project always emits BOF1R.exe; scripts now accept it and copy it to BOF1R for the fb2 rig.

Skipped / unchecked: interactive rig re-run (BOF1R_VPAD_FILE dev hook gone from fw-work source; carried over via file-identity check); Esc-cancel of a capture (no keyboard injection in this VM; 3-line branch mirroring the menu's other Esc handling); Windows-native compile (no Windows toolchain here; MinGW syntax check blocked — no Windows SDL2 headers on this VM; release pipeline + Gemini cover Windows); >=6-controller real-hardware matrix — GEMINI's QA, pending post-merge, never a merge blocker. Known rig quirk (pre-existing, both builds): the fb2 Quick Save check reports sram_exists=false — older fb2 runs show the same; the save path is untouched by this change.

## v0.4.4 QA Edge and Progression package round (Muse, 2026-12-04)

Package verdict was PASS on progression with two medium rendering
bugs, both in the 3.8/Part 4 frontier provider in src/field_view.h;
the Camlon Shops and Parity package escalates the same two bugs
with more scenes (not claimed this round). Claimed on the board
first (commit a353c7c0), fix shipped as PR #22 (branch
muse/bof1r-v044-edge-fix, head 086361a0), board row marked Ready
for merge. One file changed: src/field_view.h (+203/-0).

- EDGE-V044-01 (phantom third bed): a genuine empty room-boundary
  cell (tile 0) in the streamed east band of a burning-house
  interior was classed as a frontier hole (its run to the frontier
  was all zero) and mirror-filled, painting the bedroom's wall
  pillar — and a third bed — outside the room.
- EDGE-V044-02 (mirror erases real art): frontier cells (win_col
  >= 32 / <= -3) were never checked for genuineness — dense layers
  always mirrored, sparse layers always clipped — erasing loaded
  art in the outer 6 px: Drogen's east stone wall (98.2% of the
  strip wrong), Elder's Hall staircase, Camlon boulders, and in
  Camlon Castle 1F North Hall a real staircase (replaced by a
  mirrored pillar/fountain slice) plus a genuine black void
  overpainted with a phantom wall. Gemini's published A/B numbers
  were re-measured locally on the rig and matched exactly on all
  9 pairs before any code was touched.

Root cause: the provider's rules encode "the ring past the stream
edge holds stale data", which is only true for cells the game
never wrote for their current map position. Bounded maps are
loaded wholesale on entry, so their frontier cells are genuine.

Fix — write-tracking genuineness: track_layers() (called from
update_field_view on every field frame while the frontier is
enabled) diffs each present 512-wide layer's tilemap against the
previous frame's VRAM and records, per cell, the absolute map
column it was last written for. The absolute frame accumulates
scroll deltas (a slot's absolute column is invariant until it is
rewritten, so reuse 64 columns later is not mistaken for the old
tenant); a screenbase/size change or a >8-tile scroll jump resets
a layer's records and the same frame's diff re-marks what the
jump changed — a map load during a fade and a savestate restore
both arrive as one large diff against the frozen previous field
frame, because the tracker only runs on field frames. The
provider returns KeepWrapped for any cell written for the very
column it now maps to (compared modulo the 64-tile ring; the
antipode slot is the same cell at +32/-32 and the same map column
on a 512-wide map), checked before the dense/sparse split; every
other cell takes the pre-amendment mirror/clip rules unchanged.
qualify() is untouched. Cold start (no previous frame, once per
process) rations trust by shape: nonzero cells count as written,
zero cells only when the ring is one whole wrapped map (loaded
content in both frontier zones, >= 8 nonzero cells each) — a
streamed coast's all-zero frontier zone stays untrusted and
mirrored. Kill switch unchanged: GBARECOMP_BOF1R_FIELD_FRONTIER=0
also stops the tracker.

Verified (Linux rehearsal rig, 9-patch build of current main,
pixel-measured A/B against the base build at frontier on/off):
shrine interior (Drogen, state_field_p2) margins pixel-identical
to frontier-off in all four zones (base f1 was 91.5% L-out /
86.9% R-out wrong — the erased staircase/wall corner is back);
overworld near Camlon identical to frontier-off everywhere (base
up to ~64% wrong); coast state (never-streamed east frontier)
east side pixel-identical to the base mirror and west side
identical to frontier-off (genuine streamed content the mirror
was replacing); after a 360-frame observed eastward walk an
unstreamed frontier is still mirrored (no trust leaks); shrine
east map-edge void stays 100% black; Part 4 Drogen North route
re-run: black bars 0 at every step on base and fixed builds,
margins match frontier-off (residuals of 5-10% of the 6 px strip
at the later west steps are cells whose writes were never
observed — they keep the old mirror behaviour, not a regression);
centres 0 px different in every A/B pair across all scenes;
FULLY_STATIC, 0 misses, 0 interpreted instructions; MinGW
x86_64 syntax pass clean with the project's flags; no platform
APIs in the change.

Skipped / unchecked: Gemini's burning-house states were never
shipped (their v0.3.7-era states fail to load: ROM SHA-1
mismatch), so EDGE-01 has no direct local repro — its mechanism
is proven from the code path plus Gemini's pixel-verified
captures, and the same false-hole class is covered locally by
the shrine interior and the shrine map-edge void. Camlon Castle
1F North Hall was not reached in the rig (bounded route attempt
from the west overworld state ended at an unstreamed coast
frontier, itself a useful no-leak data point); the interior
mechanism is proven on the shrine scenes. Both are outstanding
Gemini re-playtest coverage on real Windows, noted in PR #22.
Known residuals: a cell byte-identical across a scene change is
never marked and keeps the old mirror/clip behaviour (fallback,
not a new bug); a write landing in the same frame as a scroll
step can be attributed to the adjacent column for one frame
during scroll; on a restored overworld state, frontier cells of
a wholesale-trusted first scene render wrapped until the game
re-streams them (savestate-only artifact — the shipped game has
no state loads, and SRAM/fresh-boot first scenes are genuinely
wholesale-loaded).

Review fix (2026-12-04, Codex P2 discussion r4800657202, reply r4803561289; commit e3e1c293 on the same branch): the provider compared columns modulo the 64-tile ring, so a stale ring cell was indistinguishable from its current occupant once the camera had travelled a full ring cycle (origin 33 exposing absolute column 65 in a slot last written for column 1). LayerTrack now records, per layer, whether the ring has been observed streaming since its last domain reset (streamed, with the load frame's 64-column span load_min/load_max = abs_tx-32..+31): a slot rewritten for a different absolute column, or a first mark outside the load span, proves the ring is reused for new map content. The provider compares absolute columns exactly on streamed layers and keeps the modulo-64 comparison only on layers that have never streamed (wholesale load - the legitimate bounded-map wrap). Domain reset (new screenbase/size, scroll jump >8 tiles, layer re-enable) clears streamed and re-captures the load span. Verified: synthetic harness 9/9 (reviewer's stale cell now mirrors; genuine cells kept; bounded wrap at win_col 32/33 kept; cold-start antipode closes after 1 scroll); rig A/B on a fresh 9-patch rehearsal build pixel-identical to the PR-head build (086361a0) on the full regression set - 0 px on every frame (load, Drogen North route, both coast scenes, shrine east walk, 300-frame east walk with all leg shots); centres 0 px; FULLY_STATIC, dispatch_misses=0, interpreted_insns=0. Two environment notes from this round: the rehearsal script archives the project at HEAD, so the fix had to be committed locally before the build saw it; and the VM had lost its SDL2 dev headers mid-round (restored from the Ubuntu 24.04 libsdl2-dev 2.30.0 package), plus the game now builds as BOF1R.exe (CMake SUFFIX .exe landed on main since the original round). The 'fix3' rig outputs from the original round are a superseded iteration, not the PR head - the PR head (committed 13:47 UTC) already behaved as 'fix4'. Residual: cold-start antipode trusted on the first field frame(s) after a savestate load until the first streaming write (undecidable from a single frame); MinGW x86_64 g++ is not installed on this VM (binutils only) - syntax pass skipped this round.

Lifecycle hold round (Muse, 2026-12-04, branch head 67a1cf74): the board's #22 review hold (reset the layer tracker and previous VRAM on savestate epoch changes, field exit/re-entry and scene changes; verify the same-screenbase small-scroll return) is addressed in src/field_view.h. field_view_v2::reset_tracking() clears all four LayerTracks and prev_vram_valid; it runs on track_layers' own epoch check and update_field_view's epoch block, on battle and menu/title frames, on every leaving-the-field frame (transition, forced blank, narrow viewport), and — per task 14's refinement — on an in-field MAP_ID change: note_map_id() reads the scene record's MAP_ID (u16 at IWRAM 0x2484, the identity battle_view keys on) on every field frame and resets before that frame's diff; screenbase/scroll are never map identity, and the tracker is kept across transient zero-qualified-side frames while still in field. Rig verification of the resets exposed a real companion bug class: on a cold frame (first frame after any reset) the whole ring is marked in one diff, and cells whose recorded column only matched by ring coincidence vouched for wrapped repeats — Camlon north_a in one direction (155 px of genuine tiles 113/114/115 mirror-erased by the OLD builds through provenance carried across a savestate load) and the Part 4 Drogen North route in the other (the whole EDGE lineage mirror-filled genuine empty BG2 cells over BG3 ground, 338/323/316/288 px across the westward shots, because a cross-scene VRAM diff at town entry never marked them). The fix gives cold-frame marks their own provenance (cold[64][64] + cold_whole, mirrored in LayerLatch): a cold mark vouches for a ring repeat only when the cold ring proved one whole wrapped map and the layer has not since proven to stream. Final numbers: harness 30/30 (pristine e3e1c293 fails exactly the 9 new checks it can express, T6–T10; reset-only fails 4; T11 covers MAP_ID); rig A/B vs e3e1c293 pixel-identical except the two restorations above, where the new build equals the frontier-off rendering; centres 0 px, Part 4 bars 0/0, FULLY_STATIC 0/0 in all 8 batches; MinGW syntax pass clean (cached toolchain — the VM's installed MinGW and SDL2 headers both vanished mid-round and were restored from cached .debs). Disclosed limit: a map change that reuses the same MAP_ID with no intervening non-field frame, epoch change or streaming write exposes no signal field_view.h can see; no such path is known in this game. The Camlon Castle 1F North Hall retest remains uncapturable here (no North Hall savestate has ever been shipped; Gemini's interior states fail the ROM SHA check) — Gemini coverage on real Windows, with the burning-house interiors.
## v0.4.4 QA EU Campaign package round (Muse, 2026-12-04)

Package verdict PASS: full EU cold-cache campaign on the published
v0.4.4 Linux release (Opening -> Burning Drogen -> Sara/Jade
cutscene -> Drogen Dragon Shrine in-game Slot 1 save -> EU
overworld -> first random battle; populated Slot 1 reloaded across
EN/FR/DE with only the locale byte at 0x7FFF differing, all other
32,767 SRAM bytes identical). 0 visual/locale bugs, 0 failed
heals, 0 SRAM corruption. One actionable item: EU cold-cache miss
PCs for profiles/eu.toml. Claimed on the board first (commit
f59509b5), fix shipped as PR #23 (branch
muse/bof1r-v044-eu-cold-cache, head d0c2fb05), board row marked
Ready for merge. One file changed: profiles/eu.toml (+247
[[extra_func]] entries). The user's go-ahead for this round was
given 2026-12-04 07:59 EST ("edge package first, then EU"); the
Edge round (PR #22) ran first.

- Set math (recomputed from the two packages' report JSONs this
  round): EU campaign aggregate unique_miss_pcs = 238; Camlon
  Shops and Parity EU run all_abfp_miss_pcs_this_run = 215, with
  new_abfp_pcs_vs_1am = 10; the computed delta (Shops list minus
  campaign list) equals the report's own 10 exactly. Union = 248.
  The prepared additions file (~/workspace/bof1r-eu-prep/, from the
  blocked first attempt) already held the 10 folded in as a second
  block with per-entry notes; the landed file merge-sorts all 247
  into one ascending block in the Part 6 JP style.
- Added: 247 entries, all mode = "thumb". Dedupe vs
  profiles/eu.toml on main: the profile had no [[extra_func]]
  entries, so 0 duplicates. Final file parses as TOML; entries
  unique, sorted ascending, all inside 0x08000000-0x08400000;
  pre-existing sections unchanged. Placement matches the JP
  precedent: these are EU-ROM addresses (different code in the USA
  ROM), so they live in the profile file, not the root game.toml.
- RESOLVED 2026-12-04 (v0.4.5 Level-up/controls QA, PR #31) — outlier
  0x08B18EC3 is a FALSE POSITIVE, not a PC: it is the 32-bit hex hash
  of the Stage-2 self-heal cache filename
  08082E8C_08B18EC3_t.{c,dll,log} for genuine Thumb function 0x08082E8C
  (already declared in profiles/eu.toml); a cache-filename regex
  mistook it for a PC because the hash starts with 08. It never
  appeared in any runtime miss log. Drop it permanently from ABFP
  seed lists. PR #23's exclusion was correct.
- OPEN NOTE — jump-table region [0x080B64D4, 0x080B65A2]: the 3
  candidate PCs are declared as [[extra_func]] (USA game.toml
  jump-table-cluster precedent, e.g. 0x08068D78/94/A6,
  0x08068E10/30/34/3C). A sized [[jump_table]] needs the abs32
  table base + CMP bound from EU ROM disassembly; no EU ROM exists
  on this VM and none may be downloaded.
- Naming: the packages say "ABFP" (the coverage/telemetry label)
  but the profile's program id is ABFX (profiles/eu.toml [program]
  id = "ABFX", and the coverage JSON agrees); board/memory text
  uses ABFX.
- Claim eligibility: Muse's Part 6 row reads "CI passed;
  launcher hold" — its remaining follow-through is Dots' (the
  PR #17 fix and CI), with no outstanding Muse work, so claiming
  EU stayed within the one-active-package rule. Part 6's board row
  was not altered.
- Shops consumption: the Camlon Shops and Parity package's EU
  list was consumed by this round (its 10 new PCs are in PR #23).
  Its JP list (186 ABFJ PCs, 112 new vs the 74-PC baseline) is NOT
  worked here — later round; the Shops package itself was not
  claimed in this round.
- Verification limits: the 247 are proven real functions by
  Gemini's own run (234 of the campaign set compiled into the heal
  cache, 0 failed). Live EU cold-cache 0-miss confirmation is
  Gemini's next EU run (no EU ROM on this VM, same as the JP
  round). A codegen-static rehearsal build was NOT run this round:
  the fresh local clone was flagged by a runtime execution-risk
  check and left untouched, so all file work was done through the
  connector on fetched text copies (claim, branch, PR and this
  entry all blob-verified).

## v0.4.4 QA CLI Parity and Rollup package round (Muse, 2026-12-04)

Package: launcher CLI finding + cross-region cold-cache / native
mixer rollup across all v0.4.4 QA runs (qa-1am, qa-230am, qa-345am,
qa-640am), tested on the published v0.4.4 release. USA parity is a
clean PASS (0 ABFE misses, FULLY_STATIC; centre-240px parity
0/38,400 differing pixels) — no action. Claimed on the board first
(commit 6e99fee1, blob-verified). Claim incident, recorded so the
pattern stays visible: one minute later an unrelated docs commit
(8bc77e20, launcher localization plan) landed from a pre-claim
board snapshot and silently restored this row's "Available" text —
the same stale-base class as the EU round's near-miss on Astra's
task-12 text. The round proceeded on the verified claim; the
close-out restores the row with its final Ready-for-merge state.

- JP cold-cache — LANDED as PR #25 (branch
  muse/bof1r-v044-cli-jp-cold-cache, head 7f0eaae), board row
  marked Ready for merge. One file changed: profiles/jp.toml
  (+104 [[extra_func]] entries). Set math recomputed from the
  package's reports/audit_640am_report.json against current main
  (not the stale prep clone): 204 deduplicated ABFJ miss PCs
  (186 in reports + 18 log-only); 110 already seeded in
  profiles/jp.toml (PR #17, merged); overlap 100; new = 104 —
  exactly the prepared draft's set. Merged file re-validated:
  TOML parses; 214 entries, all unique, all mode = "thumb", all
  inside 0x08000000-0x08400000 (new entries span
  0x08000DF4-0x0809E4B6); the audit's 204 are fully covered.
  Placement matches the EU/JP precedent: JP-ROM addresses live in
  the profile file, not the root (USA) game.toml. No local build
  this round (data-only profile change); live JP cold-cache
  0-miss confirmation is Gemini's next JP run — no JP ROM on
  this VM, same as the PR #17 JP round.
- EU rollup — VERIFIED NO-OP, nothing landed. The rollup's 248
  EU (ABFX) PCs vs profiles/eu.toml on current main (247
  entries, PR #23, since merged): audit minus eu.toml =
  {0x08B18EC3} exactly — since resolved 2026-12-04 as a false
  positive (cache-filename hash for 0x08082E8C, PR #31); eu.toml
  minus audit = empty.
- CLI-V044-01 (Low) — CLASSIFIED TO DOTS, no fix. Verified live
  on current main: in scripts/setup-linux.sh's argument loop,
  --region/--rom/--language are handled in space form only;
  everything else falls through `*) args+=("$1")`. So an unknown
  flag (--bogus-flag) or the equals form (--region=invalid)
  lands in args[] — failing later with rc=1 ("Place a verified
  ROM in game/ or pass --rom."), or forwarded to the compiled
  game binary when a ROM is present. (The space form
  `--region invalid` IS rejected rc=2 by the post-loop case
  check.) Package's fix direction: handle --region=* alongside
  --region and reject unknown --* flags with rc=2 unless after
  `--`. Launcher script = Dots' territory; not touched here.
- EU/JP native-mixer gating — INVESTIGATION ONLY, no code
  change. The guard: src/main.cpp wraps
  bof1r::mixer::install() in
  `#if !defined(BOF1R_REGIONAL_PROFILE)` (line ~416 on current
  main; the v0.4.4 package cited :378 — same guard, drifted
  lines). Sibling guards wrap the rest of the USA-only wiring
  (builtin ROM SHA-1, widescreen/title hooks, --rom-sha1
  injection), so EU (profile 1) and JP (profile 2) builds skip
  the whole block, mixer included. What install() arms is
  USA-specific by construction (src/native_mixer.h): a hook on
  the USA SoundMainRAM loop at IWRAM 0x030054B0 whose constants
  are USA-ROM-derived addresses — exit 0x030056AC, save cell
  0x03005600, staging buffer 0x030058E0, and 48 slot words
  validated against three 6-word step templates from the ROM
  table at 0x03005614. Its proof is USA-only: offline sim
  939/939 bridges bit-exact against a USA instruction trace,
  end-to-end A/B identical on USA savestates. No EU/JP driver
  layout has ever been measured, and the regional ROMs are
  different code (established for JP in Part 6), so the
  template table, staging buffer, save cell and loop entry
  must be re-derived per ROM — the mp2k family being shared
  across localizations in principle does not move addresses.
  Safety shape if the guard were simply deleted: the hook
  declines (interpreter bridge runs the pass exactly as
  before) on any entry state or slot word it cannot prove, so
  the likely outcome is "declines every pass" — but likely is
  not proof; a regional layout coincidentally satisfying the
  slot-word checks with different semantics is exactly what
  the USA A/B gate existed to exclude, and the framework
  mixer's A/B failure on this driver family (silence where
  the guest plays full-level audio, 2026-12-02) shows the
  cost of assuming. Do NOT retry the framework mp2k_native_mix
  route either (recorded above). Cost of the status quo
  (Gemini v0.4.4 rollup): EU 66,680,169 and JP 50,257,445
  interpreted instructions per campaign vs 0 for USA — on USA
  the interpreted mixer was the ~3/4-speed pacing cost before
  the hook. Safe validation path, per region, in order:
  (1) derive the regional driver layout from the EU/JP ROMs
  (loop entry, template table + step classes, staging buffer,
  save cell, epilogue) — needs the regional ROMs, which are
  not on this VM; (2) offline trace simulation to the USA bar
  (bit-exact incl. registers, flags, per-instruction cycles);
  (3) in-game GBARECOMP_BOF1R_NATIVE_MIXER=verify
  (predict-only, never alters execution) across
  title/field/battle; (4) end-to-end A/B, hook off vs on —
  state hash + cycle count + audio capture identical at every
  checkpoint; (5) only then ungate that region, as its own PR.
  Coordination: this needs Dots (profiles and launcher
  integration are his, and the guard sits inside the regional
  wiring block) and Gemini (real-ROM playtest evidence).
  Until step (1) is even possible, the guard stays.

## v0.4.5 Stable Release QA package round (Muse, 2026-12-04)

Package verdict PASS across USA, JP, EU on the published v0.4.5 release (Linux ZIP, SHA-256 verified; main @ 1e75b3e at test time). Claimed on the board first (commit ca3b2a5c), closed with no code changes — both actionable items were already covered on current main by merges that landed after v0.4.5 was cut:

- 63 "remaining unseeded" ABFJ PCs: recomputed from reports/jp_eu_v045_report.json against current main — all 63 are already in profiles/jp.toml (all inside the PR #25 block of 104; jp.toml now 214 entries: 110 from PR #17 + 104 from PR #25). The package tested v0.4.5, whose jp.toml carried only the 110, so it reported them as unseeded. 0 new. Live JP 0-miss confirmation remains Gemini's next JP run.
- 62 EU en miss PCs: all 62 already in profiles/eu.toml (247 entries, PR #23). 0 new.
- UPD-V045-01 (Low) classified to Dots: headless --check-update with no DISPLAY/zenity — scripts/omni-update.py dialog() (~line 198) falls to the else branch and returns False silently when ask=True, so the update-available prompt is swallowed and the check exits 0. Fix direction: print the notice to stdout/stderr in the no-GUI-backend branch even when ask=True. Omni/launcher territory; not fixed here.
- Verified PASS, no action: updater prompt exact (v0.4.4 -> v0.4.5), 5.1 Controls live (F1 menu, custom keybinds.ini [pad1], Reset restores all 10 defaults), USA cold-cache FULLY_STATIC 0/0, binary shrink 67.79 -> 46.88 MB (PR #20), EU locale switch byte-exact except 0x7FFF, JP 110-PC seeding verified live (overworld 74 -> 42, battle 186 -> 63, 0 failed heals).

## v0.4.5 Level-up Controls and EU/JP QA package round (Muse, 2026-12-04)

Package verdict PASS (0 new regressions on published v0.4.5). Claimed on the board first (commit 2d3fc865), fix shipped as PR #31 (branch `muse/bof1r-v045-lvl-eu-jp`, head e001e91d), board row marked Ready for merge. One file changed: profiles/eu.toml (+1 [[extra_func]] entry + header comment correction).

- EU: landed 1 new cold-cache PC — 0x0808240A (battle flee-exit; RIGHT+A fled cleanly to overworld in 2 tries, 106 cold misses, 0 failed heals). Verified absent from eu.toml on current main before landing. File now 248 entries, TOML-validated, unique, all thumb, all inside the 4 MB ROM, sorted ascending. 0x08082E8C confirmed already declared.
- JP: 0 new. The package's 9 "new" ABFJ flee PCs (0x0803FEAC, 0x0804001C, 0x080400DC, 0x0804014A, 0x080401C4, 0x080401CC, 0x0804020C, 0x0804095C, 0x08040966) are all already declared in profiles/jp.toml (PR #25 block, 214 entries) — verified against current main; the package's "new vs 10 AM Round 1" claim does not hold against the merged file. Same pattern as the v0.4.5 Stable Release round's 63 "remaining" PCs. The report JSON's 10th flee delta PC (0x0803FEA4) is also already declared.
- 0x08B18EC3 RESOLVED as a false positive (see the corrected notes in the EU Campaign and CLI Parity round entries above, and the eu.toml header): the 32-bit hex hash of the Stage-2 self-heal cache filename 08082E8C_08B18EC3_t.{c,dll,log} for genuine Thumb function 0x08082E8C. A cache-filename regex in the 1 AM report mistook it for a PC because the hash starts with 08. It never appeared in any runtime miss log (recomp_coverage_ABFP.json, recomp_master_misses_ABFP.toml.frag, session logs). Drop it permanently from ABFP seed lists. PR #23's exclusion was correct.
- Verified PASS, no action: USA level-up LV 1 -> LV 2 (HP +7, Str +2, Vig +2, Agi +1, Wis +2; FULLY_STATIC, 0 ABFE misses, 0 interpreted insns), 5.1 controls persistence (custom keybinds.ini [pad1] survives close + relaunch; Reset restores a=1, b=2).
- Outstanding coverage: Gemini's next EU run for live cold-cache 0-miss confirmation of 0x0808240A (no EU ROM on this VM). JP flee-to-overworld itself unconfirmed by the package (RNG failed 4x, Ryu wiped out, clean exit to Drogen Dragon Shrine) — Gemini coverage, not a code item. No local build this round (data-only profile change).

## v0.4.5 Chest, Gear, Performance and Language QA package round (Muse, 2026-12-04)

Package verdict PASS (0 new regressions on published v0.4.5; main @ 3d22a68 at test time, PRs #22, #26, #27, #28 open). Claimed on the board first (commit 2080093c), closed with no code changes — every section verified PASS and independently re-checked against the package's own report JSONs and media (all screenshots real PNGs, all status fields PASS).

- USA Camlon Castle 1F chests + Gear/Opt: FULLY_STATIC, 0 ABFE misses, 0 interpreted insns, Lblk=0 Rblk=0. Both NE chests opened ("You take 70.Z." x2); Zenny persisted 33Z -> 173Z (exact +140Z). Gear stats verified (Attack 15, Defense 19, WPN Dirk, SHD WoodSH, AMR Robe, HLM Bandana); the no-empty-unequip behaviour is the authentic GBA game's own limitation (A/L/R/START no-ops, SELECT closes), not a recomp bug. Opt. Dash toggled Auto -> Reg.
- Task 13 performance (PR #20 compact codegen, 120-frame headless warm-cache stepping, 0 dispatch misses): v0.4.5 sustains 392.6-446.5 FPS (>6.5x realtime) in all 4 scenes alongside the -30.86% smaller binary. Deltas vs v0.4.4 are -0.49% to -4.13% (field -1.77%, overworld -0.49%, battle -0.76%, menu_main -4.13%), attributed by the package to single-run variance and concurrent host CPU load; no action. Watch item (not a fix): menu_main is the largest single delta (-4.13%, 2.442 -> 2.547 ms/f) — worth re-checking on a future bench run if it repeats, but one run at >390 FPS is not a regression.
- Localized task 5.1 Recomp Menu + Controls page (fr/de/ja): all PASS, exit 0, glyphs crisp — fr "Menu Recomp / Version régionale / Avance rapide Non / Commandes", de "Recomp Menü / Regionale Vorschau / Vorspulen Aus / Steuerung", ja full kana with dakuten/handakuten/chōonpu. No action.
- No local build this round (no code changed; verification-only round).

## v0.4.5 Palette Reference and USA SRAM QA package round (Muse, 2026-12-04)

Package verdict PASS (0 new regressions on published v0.4.5, Linux ZIP; main @ c2d99ef at test time, PRs #22, #26, #27 open then). Claimed on the board first (commit 53b84471), closed with no code changes — every section verified PASS and independently re-checked against the package's own report JSONs, logs and media (contact sheet + all screenshots real PNGs; telemetry grep: FULLY_STATIC x13, dispatch_misses=0 x10, interpreted_insns=0 x10; zero 0x08...... addresses anywhere in the package, no action_for_muse fields).

- 3-region palette reference (center-240px mean luma/RGB, recomputed from reports/ref_r3_report.json — every delta matches the prompt table exactly): Title USA Y=77.1 / EU 57.2 / JP 94.0; Overworld (Drogen) USA 43.8 / EU 81.4 / JP 92.5; Battle (+HUD) USA 86.0 / EU 131.8 / JP 117.8; Dragon Shrine USA 25.6 / EU 95.7 / JP 98.7. USA Improved vs EU/JP is textbook SNES-palette darkening with richer saturation on gameplay frames (overworld ΔY -37.6 vs EU / -48.7 vs JP; battle -45.8 / -31.8). EU vs JP native GBA is NOT bit-identical — subtle palette/temperature divergence: Dragon Shrine EU warmer/rosier RGB=(126,81,93) vs JP cooler neutral RGB=(116,91,94), ΔY -3.1; title EU vs JP ΔY -36.7. Contact sheet: media/ref_v045_3region_palette_sheet.png (794x990 PNG).
- CAVEAT on the shrine row: the USA panel is Drogen exterior (usa_v045_04_drogen_ext.png), not the Dragon Shrine — the package's own JSON note says no USA Dragon Shrine savestate exists and USA saves were not touched. So the USA-vs-EU/JP shrine deltas (-70.1 / -73.1) compare different scenes and are NOT apples-to-apples; only the EU-vs-JP shrine delta (-3.06) is a matched comparison (both Slot-1 reloads of the shrine). Anyone citing the shrine row must use the EU/JP pair, or re-shoot a true USA shrine frame.
- Relevance: this is the USA reference data the JP palette hold (c2d99ef) was waiting on. Palette implementation itself stays with task 7.2 (Astra — PR #27 already merged on current main, restoring EU field/battle palette; PRs #29/#30 stacked for USA Improved color groups in matching Japanese battles) and task 20 (global SNES palette toggle, TBD). No Muse work; the package data describes v0.4.5's pre-#27 palettes, so re-benchmark EU/JP against this reference after #29/#30 land if the palette work needs a fresh baseline.
- USA submenus + real SRAM (284x160, cold cache): FULLY_STATIC, 0 ABFE misses, 0 interpreted insns across all 4 sessions. Gear verified (WPN Dirk, SHD WoodSH, AMR Robe, HLM Bandana; Attack 14, Defense 18), Info full stat sheet (Strngth 10, Vigor 10, Agility 8, Wisdom 12, Luck 12, EXP 0/10), Opt. (Text Speed Fast, Dash Auto, Music On), all Lblk=0 Rblk=0. Real Dragon Shrine SRAM save to Saves/bof1_improved_usa.sav (32,768 B, sha256 changed after save; dialogue "Your journey has been recorded"), then cold-booted BOF1R-game with NO savestate and reloaded Slot 1 cleanly into the shrine. Camlon Castle 1F west chest corridor + NE two-chest room reached (Lblk=0 Rblk=0, 0 misses); chests themselves were not opened this round — a random encounter triggered at the east doorway first (chest opening was already verified in the Chest/Gear round: both NE chests, +140Z exact).
- Non-ASCII + space path CLI smoke: ./BOF1R.exe --help and --check-update from "BOF1R Café 竜/" both exit 0, zero regressions. Note: --check-update printed "Updates are not offered for unstamped development builds" because the scratch copy is unstamped — not a regression; UPD-V045-01 (headless --check-update silently swallowing the prompt) is already classified to Dots.
- No local build this round (no code changed; verification-only round).

## Task 15 — Recomp Menu: Quit Game (Muse, 2026-12-04)

- PR #40 (branch `muse/bof1r-task15-quit-game`, head 232b0ba6) — Ready for merge. History: claimed 2026-12-04, paused the same day when the PR #22 lifecycle hold + a new package preempted it, released back to Unassigned at Adeel's direction (0fb7deaa), re-claimed at his direction (5d4eca30) and finished.
- Implementation: framework patch `patches/gbarecomp-bof1r-quit-game.patch` — Recomp Menu row 5 "Quit Game" localized EN/FR/DE/JP (Quit Game / Quitter le jeu / Spiel beenden / ゲームをおわる); confirmation page (Confirm to quit + the existing "Save in game first" warning, mirroring the language-restart page); choosing Yes sets `ev.quit` (the normal window-close clean-exit path, saves preserved); Esc/B/Start cancels; panel height 120→136; `quit_page` added to the drawn-state key (bit 32 — no collision with the 5.1 bind_check shift). Registered as the 14th patch after `bof1r-input-remap` in scripts/package-release.py and start_bof1r_recomp.ps1 (the ps1 line is the sanctioned 5.1-style registration; no other launcher file touched).
- Verification (current main, Linux rehearsal rig): patch applies cleanly in the registered 14-patch order on a pristine framework pin tree (c1a5fda) — no regeneration needed after the pause. Base (13-patch) build clean (68,919,344 B); final built incrementally on the same tree (only host_window.cpp + menu header recompiled). fb2 A/B final vs base: 0 px differ on all 15 captures, FULLY_STATIC / 0 misses / 0 interpreted insns, counters exactly at baseline (7,861 steps / 145,223,169 cycles), exit_rc 0. NOTE: in this environment the fb2 walk's savestate loads fail the ROM SHA check (states were saved against a different ROM), so its later captures are deterministic title-loop frames — identical across builds, which is what the A/B measures; the walk does not reach gameplay here.
- Windowed rig (Xvfb + XTest, real keyboard): title — F1 menu, Up wraps to the Quit Game row (screenshot-verified), Return opens the confirmation page (39,978 px diff vs main page, bbox = the panel), Escape cancel returns pixel-exact (0 px) with the process alive, Return+Return quits with exit code 0 and no lingering process. Gameplay — full new-game flow (file select → slot → name entry grid End tile at Down×6/Right×11 → options End → in-engine opening scene); Recomp Menu over the scene shows all rows incl. Quit Game; confirmation page over the scene; confirm quit exit 0. SRAM save Saves/bof1_improved_usa.sav (32,768 B) sha256 da566ffd… identical before/after the quit. Rig gotcha worth keeping: without keybinds.ini the framework defaults are X=A / Z=B (the launcher's Z=A mapping comes from the keybinds.ini it writes).
- MinGW x86_64 syntax pass clean on both patched framework files (host_window.cpp, bof1r_recomp_menu.h) using the real build flags + SDL2 2.32.10 MinGW headers.
- Yes/No confirmation (Adeel's direction, later 2026-12-04; PR comment https://github.com/Adeelshah001/bof1-Recomp/pull/40#issuecomment-7426026606): the confirmation page now renders selectable Yes/No rows (y 64/80) under the prompt + warning, with the standard highlight bar; `quit_row` (0 = Yes, 1 = No) joins the drawn-state key at bit 33. No existing confirmation-selection pattern exists in the menu, so the default is **No** (quit_row reset to 1 every time the page opens). Navigation: Up/Down/Left/Right (arrows or D-pad) toggles, A/Return/Space chooses; Esc/B/Start still cancel to the main page. Localized via the Copy table: EN Yes/No, FR Oui/Non, DE Ja/Nein, JP はい/いいえ (はい/いいえ glyphs pass the header static_assert for region 2). Patch regenerated against the all-but-quit tree (169 → 187 lines, same 3-file branch diff); verified to apply in the registered order on a pristine pin tree and reproduce the build-tree files byte-for-byte. Rebuilt incrementally (host_window.cpp only); fb2 A/B still 0 px on all 15 captures, FULLY_STATIC 0/0, baseline counters exact, exit_rc 0. Windowed rig7 (~/workspace/bof1r-t15-rig7.py, output ~/workspace/bof1r-t15-rig7-final/): title confirmation opens with highlight on No (screenshot a04); Up → Yes (a05) differs by 35,392 px confined to the two option rows (bbox x 211–643, y 231–321; band profile nonzero only at view y 216–336); Down returns pixel-exact (0 px); choosing No returns to the main page pixel-exact (0 px), process alive; choosing Yes exits 0 with no lingering process. Gameplay phase (rig6 new-game flow + in-game save): identical highlight-move diff (35,392 px, same bbox), Yes exits 0, SRAM sha256 da566ffd… (32,768 B) identical before/after. MinGW x86_64 syntax pass clean again on the updated files (system x86_64-w64-mingw32-g++ + SDL2 2.32.10 MinGW headers, real build flags).
- Outstanding: Gemini real-Windows quit test post-merge (keyboard + controller; the controller accept/cancel path shares the handler code but was not exercised on hardware here). FR/DE/JP confirmation pages verified as binary strings + shared render path; only EN pages screenshot-verified.

## v0.4.6 JP Palette Root Cause and EU/JP — Muse, 2026-12-04 (COMPLETE — no code change; fix already on main via PR #35)

- Package: Gemini round-2 (v0.4.6, 7f4692d). Claim e3c0c9ea. Everything else PASS (JP cold-cache deeper run 0 misses; EU FR/DE locale switch + PR #27 palette persistence + Drogen shop 0 misses; USA widescreen control 0 misses). Only defect: PAL-V046-01.
- ROOT CAUSE, DERIVED (not guessed) from Gemini's live breakpoint trace at 0x080A0030 (two encounters) + `patches/gbarecomp-bof1r-jp-a0-palette.patch` + `scripts/prepare-region.py` + `tests/fixtures/jp-a0-scope.cpp`: the Drogen grassland battle is logical scene **4** (`iwram[0x24AB]==4` in both battles), and the group that must fire is **scene4** (PR #35, on main, not in v0.4.6). Its first copy `{0x081A01C0, 0, 32}` matches the live CpuFastSet call on every predicate: source, dest (shadow 0x02020E20), R2==8 (32 bytes), LR 0x08028D7F, stack+44 0x080285AB, CPSR 0x3F, scene mask bit 4. A4 (mask scenes 1|3, single 96-byte copy) can never fire for this battle: the game copies one 32-byte palette per CpuFastSet (live R2==8) while A4's HLE branch demands R2==24 in one call; the fixture itself asserts R2==8 must fail for a 96-byte copy. `iwram[0x24A8]==1` is a different field — nothing in the codebase treats it as a scene selector. The first 32 bytes of a4 and scene4 palettes are identical (same donor 0x1A1EDC hashes in prepare-region.py); they diverge after byte 32 (a4 continues the contiguous block, scene4 takes 64 bytes from 0x1A0220) — consistent with the shadow's 45/96 diffs vs the contiguous stock block.
- Earlier BIOS suspect REFUTED by the trace: the Session guard passed on the open BIOS and the override installed; the real BIOS fails the SHA-1 guard and breaks static coverage, but that is not why the palette never applied.
- PROPOSED FIX (coordination posted on the board, 7.2/Astra): backport PR #35's scene-4 group `Group{1u<<4, "omni-jp-scene4.palette", "8836f173739ebeb262bad47a52dc972abfea7e40", {Copy{0x081A01C0,0,32}, Copy{0x081A0220,32,64}}, 56}` into the header. No guard-predicate change is needed. A4 stays for scenes 1/3. Open questions for Astra: whether scenes 1/3 ever issue a 96-byte CpuFastSet (if the game always copies 32 bytes at a time, A4 can never fire either); whether the scene4 second copy (64 bytes from 0x1A0220) is observed live past frame 0 (the trace only covers frame 0 — the first copy firing is what the grass/dirt probe checks).
- CLOSE-OUT (2026-12-04, after Adeel's 18:47 EST go-ahead): the proposed fix turned out to be ALREADY ON MAIN — PR #35 (a086d2d) added exactly the scene-4 group above to `patches/gbarecomp-bof1r-jp-a0-palette.patch`, and `tests/fixtures/jp-a0-scope.cpp` asserts groups[4].scene_mask == 0x10. v0.4.6 (7f4692d) predates it, so there was nothing to backport and no PR to open. No code edited; no launcher files touched.
- VERIFIED on a fresh current-main JP build (git archive of main + all 13 launcher-order patches applied cleanly on framework pin c1a5fda, setup-linux.sh --region jp): the build's game-data ships `omni-jp-scene4.palette` beside `omni-jp-r3.gba` — SHA-1 8836f173739ebeb262bad47a52dc972abfea7e40, equal to the header digest — exactly where the palette Session loads companions from (the ROM's parent folder), so the current pipeline DOES ship it (the question left open in the diagnosis is answered). The JP game boots, passes title/file select, plays through the full intro (dragon vision, elder dialog) into controllable field gameplay; every JP session log this round reports `self_heal_coverage=FULLY_STATIC dispatch_misses=0 interpreted_insns=0` (the Session only arms when the prepared JP ROM hash 4ec64573… and the open BIOS hash match, so static coverage at 0 misses confirms the guard passed). USA regression: a current-main USA build from the same tree boots to its title screen, FULLY_STATIC/0 misses — the hook is JP-hash-gated and does not touch other regions.
- NOT CAPTURED: the live scene-4 battle-frame pixel census. Scripted drivers (4 variants) and a manual frame-by-frame drive reached controllable field gameplay inside the intro house but never exited it (the house's stair/corridor layout defeated blind navigation; the intro itself, dialogs included, works end to end). The battle pixel proof therefore rides on Gemini's published-release retest, which the v0.4.6 Stable Release triage (Codex, Complete) already keeps open; the shipped code path is byte-for-byte the one Gemini's live trace specified, and the palette-file shipping + Session-arming preconditions are now verified on current main. The two Astra questions above remain open.

## 2026-12-05 · Recovery freeze and release reconciliation

Astra is the sole recovery engineer. The one-package handoff recorded above was superseded by 07353e5. After explicit restart approval, use the latest published stable release and three regional packages per chime. Main contains the v0.4.8 Windows repair and later unreleased USA/JP coverage. The active Windows launcher source is root BOF1R.cpp. launcher/launcher.cpp is historical. EU uses program ID ABFX. Historical QA telemetry also uses ABFP. Preserve each source label when joining evidence.

Recovery operating rules now live in /AGENTS.md. The owner confirmed the other agents stopped. Historical assignments and schedules are suspended. Astra is the sole integrator and tracker writer. The owner will arrange an independent read-only review.
