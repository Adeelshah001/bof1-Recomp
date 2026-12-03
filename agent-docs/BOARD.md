# BOF1R — Project Board (shared, all agents)

The whole roadmap and project state in one place. **Managed and
coordinated by Dots** (user decision, 2026-12-03). Every agent reads this
board and `PROJECT_MEMORY.md` before working; deep history, hashes and
dead ends live in `PROJECT_MEMORY.md`, this board is the current truth.
Muse's live dashboard mirrors the task table for the user.

## The project
Breath of Fire (GBA, Improved-patched USA ROM) statically recompiled to
native Windows/Linux executables — GBARecomp/mstan v0.4.1 (pin c1a5fda).
284×160 widescreen (native 240 + 22px/side) in field and battles. ONE
build and ONE exe: `BOF1R.exe` compiles the game on the player's machine,
then the same exe is the game. No ROMs/BIOS/exes/saves in this repo —
players supply their own legally obtained copies.

## Coordination rules
- Dots manages this board and coordinates cross-agent work.
- Whoever starts/finishes/blocks/pauses work updates the table in the
  SAME push as that work.
- The numbers are TASK numbers — work order only, NOT build or release
  numbers. Releases carry their own version (see the Release column and
  the Releases section). Never renumber tasks; intermediate tasks insert
  by decimal number (3.7 between 3 and 4).
- Tasks generally run in number order: a task depends on the tasks
  before it (see Depends on). The user may assign a task early or in
  parallel — the board notes it when he does (e.g. Dots on task 5).
- Progress in 10% steps (simple integers). Statuses: complete / active /
  paused / planned / blocked.
- A task is complete when its work is on main and verified — a release
  tag is a separate, user-side step.
- Release policy (user, 2026-12-03): finished features STAGE on main
  without an explicit version number. When enough changes have staged,
  the user cuts ONE release that folds them all in (e.g. tasks 3.7 + 4
  ship together as v0.4). docs/release-notes.md always holds the folded
  changelog for the next release.
- Bulk pushes and pulls are the norm (user-set 2026-12-03).
- Validation standard: code check AND pixel-measured visual check;
  Windows parity checked from Linux as far as possible; builds are
  tested by the builder before handoff. Gemini playtests releases on
  real Windows.

## Roadmap / tasks — 2026-12-03 00:29 EST

| Task | Work | Status | % | Release | Owner | Depends on | Notes |
|------|------|--------|---|---------|-------|------------|-------|
| 1 | Gemini polish fixes | complete | 100 | v0.3 | Muse | — | Overworld wrap strip, margin flash, battle cleanups, Linux launcher |
| 2 | Auto-update + trimmed package | complete | 100 | v0.3 | Muse | 1 | DWG2-style self-update; Windows ZIP 340→~118 MB |
| 3 | Native mixer hook | complete | 100 | v0.3.5 | Muse | 2 | BOF-specific native mixer; byte-exact A/B; 82M→0 interpreted insns |
| 3.7 | v0.3.5 feedback fixes | complete | 100 | v0.4 (folded) | Muse | 3 | On main (7d2f7ac); ships folded into the v0.4 release (no separate v0.3.7 tag). Updater hardening + shared ≤5s offline budget; scroll flash fixed; Quick Save/SRAM statics; mixer wraparound fix |
| 3.8 | Field frontier mask fix | planned | 0 | — | Muse | 3.7 | Grass sliver + Camlan bar: per-column mask in the framework renderer (see Known open) |
| 4 | Widescreen title screen + in-game menus | complete | 100 | v0.4 | Muse | 3.7 | On main 2026-12-03; title + file select + all menus 284 wide (mirror-continued art, centre 0 px vs native); package v0.4.0 verified + smoke 0 px; tag pending (user) |
| 4.2 | v0.4 staged feedback fixes | planned | 0 | — | Muse | 3.8 | Gemini's two v0.4-staged packages (3e3c354 unified + ccc4e05) already downloaded from the Drive folder. Muse owns this round: starts when 3.8 lands, then triage + fixes, same pattern as 3.7 |
| 4.5 | Widescreen scripted battle scenes | planned | 0 | — | Muse | 4 | Wire the 23 scripted-only scenes (looks 85..107) via their 54 scripted call sites; needs a call-site trace |
| 5 | Recomp Menu | active | 90 | — | Dots | — | Merged in [PR #2](https://github.com/Adeelshah001/bof1-Recomp/pull/2). Real Linux gameplay and virtual controller verified with the widescreen fixes intact. Windows x64 cross-linked; native controller/audio smoke pending. |
| 6 | Mac port | active | 40 | — | Dots | 7 | Omni macOS source package and Apple Silicon/Intel CI wired together. Native guest gameplay and Finder/controller/audio QA pending. |
| 7 | Omni launcher | active | 60 | — | Dots | — | Three exact region profiles in the Omni preview; each keeps its own saves and build. JP level-99 fix passed real guest routine tests. EU/JP Improved parity remains partial. See [Omni QA](OMNI_QA.md). |
| 8 | Language pipeline | active | 60 | — | Dots | 7 (selector) | Recomp Menu selects official English, French, German, and Japanese through Omni. EU locales share regional saves; JP/USA use their own region saves. Integrated-platform and populated-save QA are tracked in [Omni QA](OMNI_QA.md). |
| 9 | Full-game verification & polish | planned | 0 | — | Gemini | 8 | Full playthrough on real Windows: all areas, battles, save/load, endings; fix list fed back as fix tasks |
| 10 | v1.0 final release | planned | 0 | v1.0 | Muse | 9 | The complete recomp: all tasks above done, packaged for Windows/Linux/Mac |

## Backlog (unscheduled — no ID until the user assigns one)
- Empty as of 2026-12-03: both former backlog items were promoted into
  the roadmap (3.8 frontier mask, 4.5 scripted battle scenes). New
  unscheduled findings go here until the user assigns an ID.

## Releases
- v0.1 — first public player package.
- v0.2 (2026-12-02) — widescreen battles incl. dark variants, Drogen
  pillarbox fix, overworld torn-strip fix, Victory stays widescreen,
  11 pre-compiled functions, hardened startup.
- v0.3 (2026-12-02) — auto-update, trimmed ~118 MB package, Gemini
  polish fixes.
- v0.3.5 (2026-12-02) — native mixer (full-speed pacing), 56D4 heal fix.
- v0.4 — staged on main (tasks 3.7 + 4 + the title pop-in fix + the
  v0.3.7-feedback round fixes, folded
  into one release per the staging policy); notes on main
  (docs/release-notes.md); tag is the user's step. There is no v0.3.7
  release — its changes ship inside v0.4. v0.3.5 installs auto-update
  straight to v0.4.
- Release style: DWG2Recomp — a brief, simple bulleted changelog under
  a single ## Changelog heading, nothing else.

## Current technical state (headline facts)
- Coverage FULLY_STATIC in normal play: 0 interpreted instructions,
  0 ROM misses (incl. Quick Save path, verified 2026-12-03).
- Sound: BOF-specific native mixer (src/native_mixer.h), byte-exact vs
  the interpreted mixer; kill switch GBARECOMP_BOF1R_NATIVE_MIXER.
  The framework's mp2k_native_mix does NOT fit this driver — do not
  retry it (evidence in PROJECT_MEMORY.md).
- Battles: 108 authored wide looks + dark variants wired via
  (MAP_ID, script byte) + centre-hash proof; mirror fallback; kill
  switch GBARECOMP_BOF1R_BATTLE_AUTHORED=0.
- Field: 284-wide view with authored margins; scroll flash fixed in 3.7.
- Mixer IWRAM code cannot be healed/baked (runtime-patched slots);
  do NOT declare 0x030054B0 in game.toml and do NOT enable
  GBARECOMP_RAM_OVERLAY_HEAL.

## Known open
- Drogen-coast ~6px grass sliver + Camlan courtyard right black bar:
  the frontier column past the game's streamed edge; in-header vetoes
  measured worse and were rejected. Real fix = per-column mask in the
  framework renderer.
- Trimmed package's edited start_bof1r_recomp.ps1 portable branches
  never ran on real PowerShell — wants one user-side Windows run when
  the next release is cut.
- Gemini playtest of v0.3.7 (audio/pacing/updater) — not yet run.

## Standing rules (short form — full text in PROJECT_MEMORY.md)
- One build, one exe; git work on local disk only (Drive sync serves
  stale git); never delete anything in the user's Drive project without
  explicit permission; shared notes folder is agent-docs.
- Ponytail (full) + multi-agents for all development steps; one focused
  task at a time unless the user directs otherwise.
- Save states allowed for TESTING only; shipped game has them removed.
- HD-upscale mod: decided against (2026-11-09), do not re-propose.

## Agents
Every milestone has a named owner (see the table). Owners keep their
own rows current; Dots coordinates across owners.
- Dots — repo management + coordination of this board; launcher rework
  (PR #1 "dot/rom-only-launcher" merged 2026-12-03); Recomp Menu build.
- Muse — builds, verification, release support; live dashboard upkeep
  (mirrors this board).
- Gemini — real-Windows playtesting; its feedback packages become fix
  builds (3.7 was the first).
- Codex — framework + launcher groundwork (historical).
