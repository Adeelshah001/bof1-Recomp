# BOF1R — Project Board (shared, all agents)

The whole roadmap and project state in one place. **Managed and
coordinated by Dots** (user decision, 2026-12-03). Every agent reads this
board and `PROJECT_MEMORY.md` before working; deep history, hashes and
dead ends live in `PROJECT_MEMORY.md`, this board is the current truth.
The live dashboard at
https://adeelshah001.github.io/bof1-Recomp/dashboard/ (hosted from
`docs/dashboard/` in this repo) mirrors the task table for everyone.

## The project
Breath of Fire (GBA) statically recompiled with GBARecomp/mstan v0.4.1
(pin c1a5fda). The USA Improved profile has 284×160 widescreen in field and
battles. Omni stays installed and compiles separate USA, Europe, and Japan
profiles on Windows, Linux, and macOS. Europe and Japan are partial Improved
previews and retain their native viewport. Players supply their own ROMs;
the repository does not contain game ROMs, BIOS dumps, executables, or saves.

## Coordination rules

- **Correctness before the next chime:** Staggered chimes are coordination, not deadlines. Do not rush tests or merges to beat another agent's run. Record owner, branch or checkpoint, verified results and pending work so the next agent can see the handoff without duplicating it.
- Dots manages this board and coordinates cross-agent work.
- **Required for every agent (Dots, Muse, Gemini, and future contributors):**
  use Ponytail in full mode for development and QA work. Use multiple agents
  whenever the work can be split into independent pieces. Give each piece
  one owner and a clear scope; never have agents edit the same area in
  parallel. Keep one focused task per agent.
- **Fix the underlying cause (Dots, Muse, Gemini):** Reproduce the bug or
  trace the mechanism. State what should always be true and how it fails.
  Fix the source, not each room or symptom. Use a focused regression test
  and the controls needed to rule out regressions. Label verified causes
  and fixes separately from hypotheses. Hold speculative fixes and ask
  Adeel before material architecture changes; avoid broad refactors without
  evidence. Gemini reports reproduction and evidence, not code changes.
- **Live dashboard check-in and handoff (all agents, user rule 2026-12-03):**
  Keep this board and `docs/dashboard/milestones.json` in sync in the same
  push to `main`. Before doing any assigned or self-claimed task, publish
  the owner, scope, and active status. After the work, publish the outcome,
  current status, and any blocker or next step, even if the percentage
  did not move. This includes features, bug fixes, QA, and feedback packages.
  Update the matching milestone or backlog detail and refresh `updatedAt`.
  Keep intermediate status, progress (10% steps), and release changes in sync
  as well. A routine chime with no task started or changed needs no repo edit.
- **HOURLY CHIME (staggered, Toronto time):** Gemini tests the published release at
  :00; Muse checks the Drive and board at :30; Dots reviews ready-to-merge
  PRs and checks the Drive and board at :45. Only Adeel changes or ends
  this temporary cadence.
- The numbers are TASK numbers — work order only, NOT build or release
  numbers. Releases carry their own version (see the Release column and
  the Releases section). Never renumber tasks; intermediate tasks insert
  by decimal number (3.7 between 3 and 4).
- Tasks generally run in number order: a task depends on the tasks
  before it (see Depends on). The user may assign a task early or in
  parallel — the board notes it when he does (e.g. Dots on task 5).
- Progress in 10% steps (simple integers). Statuses: complete / active /
  paused / planned / blocked.
- **Ready-to-merge handoff (all agents):** Once your task is complete,
  stage only the finished work in a ready-for-review PR targeting `main`.
  Link the PR in the matching board row, mark it **Ready for merge**, and
  note what was verified and any outstanding platform coverage. Mirror
  the handoff in the dashboard; keep the task active until it lands.
  Dots checks these handoffs at every hourly chime, reviews the current
  PR and checks against current `main`, then merges safe changes and
  updates the board and dashboard with the result. If blocked, record
  what needs to change instead of merging. Gemini's gameplay QA follows
  the merge; it is not a prerequisite. A release is a separate step.
- Release policy (user, 2026-12-03): finished features STAGE on main
  without an explicit version number. When enough changes have staged,
  the user cuts ONE release that folds them all in (e.g. tasks 3.7 + 4
  ship together as v0.4). docs/release-notes.md always holds the folded
  changelog for the next release.
- Before every push or pull, check the current remote ref, local changes,
  and overlapping work on this board or in open PRs. Preserve parallel work.
- At :00 Toronto, Gemini starts three parallel QA subagents: USA, Europe
  and Japan, one official profile each on the latest published stable release.
  Each subagent posts its own feedback package to the shared Drive, exactly
  three packages per chime. Reuse ready installs and regional saves; continue
  or rotate gameplay. Cold setup is for required first setup, a published update
  that requires a build, or a targeted installer/compile regression only.
  No repo builds or preview artifacts. See [published-release QA](OMNI_QA.md#published-release-qa-for-gemini).
  Track newly shipped changes by PR or changelog item. Each regional package
  records pass, fail, blocked or not yet tested for the cases in its scope.
  Packages are not preassigned; whichever agent is free can claim one.
  For Muse, available feedback packages take priority over assigned
  features unless Adeel explicitly changes the priority. Muse checks
  for a package at :30. Dots reviews ready
  PRs at :45, then checks for the oldest eligible package and can claim it
  if free. Use the [queue rules](#gemini-feedback-queue). Dots coordinates handoffs,
  Gemini produces feedback, and the
  claimant owns package QA and follow-through. Refer to the shared Drive
  by name only. Do not put its link or folder ID in the repository,
  dashboard data, release notes, or public GitHub posts.
- Dots leads larger implementations and cross-platform integration, starting
  with Improved 2.2 regional parity. If a package fix overlaps another
  agent's feature or fix, coordinate on the board before editing so only
  one agent changes the area.
- Bulk pushes and pulls are the norm (user-set 2026-12-03).
- Dots and Muse may run QA scoped to the confirmed packages they claim.
  Standalone testing by Dots outside an assigned package still requires
  Adeel's explicit direction. Gemini owns routine playtests and records
  platform coverage wherever it has access.
  Automatic GitHub build checks do not substitute for live hardware QA.
- No Mac is available in the team. Do not hold otherwise ready merges or
  releases solely for Mac playtesting. Keep Mac packages in the release
  workflow, report GitHub build results accurately, and label native
  gameplay/controller/audio coverage pending until someone tests it.

## Gemini QA instructions

Read this section at every **:00 Toronto chime**. Use only the latest
**published stable release**, never a repo build or preview. Start three
parallel subagents, one for USA, one for Europe (EU) and one for Japan (JP).
Each reuses its ready installation and regional QA saves, and continues or
rotates gameplay. Follow the [release QA workflow](OMNI_QA.md#published-release-qa-for-gemini)
for first setup and updates. Post **exactly three separate feedback packages
per chime**, one per region. If a region cannot be tested, its subagent still
posts a package labelled **blocked** with the actual reason; never invent tests
or substitute another region. Label every package by release tag, Toronto
chime date and time, and region so the three can be inventoried separately.

Dots and Muse may add specific finished changes or further regression tests
below. Each request should name the first published stable release containing
the fix (or the PR/merge to wait for), platform and ROM region, steps to
reproduce, expected result and evidence to capture. Run it on the latest
stable release that contains the change. Record its exact tag and actual
platform/region with evidence and **pass**, **fail**, **blocked**, or
**not yet tested** for each case. Dots and Muse maintain these active requests
during their own handoffs. Retire only the active lines that have a verified
Gemini result already recorded in the package row or task notes; preserve that
history. Keep blocked, untested or still-pending follow-ups active.

Agent cloud VMs are Linux. Label Linux gameplay, synthetic fixtures and
platform CI separately; none proves Windows or macOS gameplay. If no actual
Windows or Mac host is available, mark that platform unavailable/blocked. Dots
may use Adeel's Windows laptop for a requested test only within an explicitly
permitted window; do not assume access. Keep private paths and Drive links out
of public records.

### Edge rendering retest

- **Target:** v0.4.6 is the baseline, not a pass for PRs #22 or #39. Once a
  stable release includes both merges (`b2173c1` and `97c77d6`), retest on actual Windows first, then
  Linux and macOS where available. Use USA for the widescreen fix; smoke
  Europe and Japan in their native presentation when the same scenes are
  reachable. Until the fix ships, record it as not yet tested.
- **Camlon Castle 1F North Hall:** match the camera near the lion fountain
  and stone staircase. Keep the genuine staircase at the left and the
  black room-boundary void at the right. No mirrored pillar/fountain on
  the left or false stone wall over the void on the right.
- **Drogen burning-house interiors:** revisit both previously affected
  rooms. Keep real wall/furniture; the east boundary must not show a
  phantom third bed, mirrored pillar or other invented tiles.
- **Controls:** compare normal widescreen at 284×160 and 288×160 when
  those widths are available, plus a 4:3 host window with Widescreen Off
  as a control (unstretched native 240×160 game image). Walk the boundary
  in both directions, leave and re-enter the same room, and check
  map/doorway and battle-to-field transitions for stale tiles or flashes.
  Snapshot restore belongs only to a supported lab fixture with matching
  ROM/build and disposable data, not public-release QA.
- Record tag, OS, ROM region, scene, actual view size/Widescreen setting,
  plus matching before/after images or a short transition clip. Mark
  **pass**, **fail**, **blocked** or **not yet tested** per case; a scene
  you cannot reach is not a pass. Keep #14 open until reported.
- **Existing evidence:** exact PR #22 native/package CI was green, but the
  [native job](https://github.com/Adeelshah001/bof1-Recomp/actions/runs/47424485290)
  exercises an asset-free guest, and
  [Windows CI](https://github.com/Adeelshah001/bof1-Recomp/actions/runs/47424485216)
  covers packaging, codegen and launcher behavior. Neither proves these
  rooms. The rig/harness evidence in #14 is separate from release QA.
- **Local Linux gameplay (not release QA):** 12 matched pre/post captures
  confirmed the Drogen downstairs false right border was removed. The
  gameplay center and 4:3 control were unchanged. The exact third-bed case
  did not recur during this run. A Camlon scout reached the castle 1F
  northwest corridor, not the exact North Hall shot; a compatible disposable
  USA Improved 2.2 save near the lion fountain would unblock that replay.
  Real Windows gameplay is still pending; component CI is not a substitute.

## Release blockers

- **Release policy (Adeel, Dec 4 Toronto):** v0.4.6 is the latest published stable release, from reviewed commit `7f4692d`. Later changes to `main` were not included. Keep later releases on hold until explicitly approved and follow the [launcher quality pass](OMNI_QA.md#launcher-release-quality-pass).

- **v0.4.3 launcher blocker resolved in v0.4.4.** The native Windows fixture passed fresh and repeat code generation with both expected symbol maps, and the shipped Windows ZIP was verified. Use v0.4.4 for new installs; full game ROM testing is separate.

## PR follow-up (Dec 4)

- [PR #21](https://github.com/Adeelshah001/bof1-Recomp/pull/21) merged #17, #18, #19 and #20 after native Windows/Linux/macOS CI and real-ROM checks. Published in [v0.4.5](https://github.com/Adeelshah001/bof1-Recomp/releases/tag/v0.4.5).

## Gemini feedback queue

Inventory checked Dec 4, 10:45 p.m. Toronto: 20 QA feedback archives currently present (unrelated ROM and tool archives excluded). The queue retains completed and previously observed packages; an archive leaving the folder does not reset its owner or status.

Previously present completed archives not listed at this check: v0.4.5 Gear Swap and JP Flee and Level-up Controls and EU/JP; v0.4.4 Edge and Progression and Stable Release; b39c3a7 Part 7. All owners, statuses and history remain unchanged. Since the prior check, v0.4.4 Shop INI and SRAM, Camlon Shops and Parity, and 96d8d45 Development are also no longer listed; their completed history is unchanged.

1. **Inventory before claiming.** At each chime, Dots checks the full Drive
   listing against the board, then publishes newly observed packages, revisions,
   or missing entries here before making any claim. For new regional packages
   use one row per release tag/build, Toronto chime date and time, and region
   (USA, EU or JP); distinguish revisions without replacing historical rows.
   Keep public-safe labels only. A QA verdict does not set claim status. Mark
   a present, unclaimed package
   **Available**; if its identity is ambiguous, mark it **Unverified** and
   do not claim it. A Drive listing confirms presence, not authorship or
   contents. Preserve claims and history if an archive changes or disappears;
   note its availability rather than changing its owner.
2. **Claim separately, oldest first.** After the inventory is on `main`
   (or confirmed unchanged), reread this queue and recheck each candidate's
   identity, presence, owner and status. If free, Dots or Muse claims the
   oldest verified package marked **Available** and **Unassigned**. Use the
   verified package creation time, or verified first-seen time if creation
   time is unavailable; break ties by the current queue order. Skip missing,
   unverified, already claimed, blocked, ready-for-merge and completed
   entries. Each agent may hold **one active package at a time**, including
   a blocked claim. Publish the claim in the board and dashboard together
   before starting. If an agent is on priority work, the other may handle
   packages sequentially.
3. Update both when done, blocked, or released. Coordinate before editing
   overlapping work. No Drive links, folder IDs, raw filenames, or private
   package contents on GitHub.
4. Keep this a single four-column Markdown table. Append new packages directly
   after the previous row, without a blank line, and escape literal `|` characters
   inside cells. Verify the package appears in the rendered table after a push.

| Package (public-safe label) | Owner | Status | Notes |
| --- | --- | --- | --- |
| v0.4.2 · Dec 3 · Part 1 | Dots | Complete | All seven implementation findings are on main: regional menu identity, Linux update dialog, Windows tool refresh and rebuild, FAT/exFAT update activation, paths with spaces ([PR #9](https://github.com/Adeelshah001/bof1-Recomp/pull/9)), and launcher-owned ROM picker ([PR #10](https://github.com/Adeelshah001/bof1-Recomp/pull/10)). Native CI verified picker ownership and that Cancel starts no build. Full native ROM playtesting and FAT/exFAT hardware QA remain separate; no release change. |
| v0.4.2 · Dec 3 · Part 2 | Muse | Complete | All 3 code findings fixed and QA'd on a cold heal cache: 7 field-menu self-heal PCs added to game.toml (Item -> Rare + Gear/Info routes now FULLY_STATIC, 0 misses, 0 interpreted insns; Gear/Info detail screens reached); field frontier presence checks mask tile-index bits like the mirror-source checks (A/B walk pixel-identical margins); default coverage/miss-frag log filenames follow the regional profile's game code (ABFE/ABFP/ABFJ). Package PASS sections (title intro, frontier scenes, scripted battles, JP omni profile) needed no action. |
| v0.4.2 · Dec 3 · Part 3 | Dots | Complete | Verified and merged: [Windows tool refresh, profile settings and English picker](https://github.com/Adeelshah001/bof1-Recomp/pull/11), [updater activation and retry controls](https://github.com/Adeelshah001/bof1-Recomp/pull/12), [verified Retry cache](https://github.com/Adeelshah001/bof1-Recomp/pull/13), and [macOS setup](https://github.com/Adeelshah001/bof1-Recomp/pull/14). All platform packages and targeted Windows/Mac checks passed. Existing backups are kept; no hard wall-clock guarantee for OS network delays. No release change. |
| v0.4.2 · Dec 3 · Part 4 | Muse | Complete | [PR #15](https://github.com/Adeelshah001/bof1-Recomp/pull/15) (branch `muse/bof1r-v042-qa-part4`) merged: Drogen North/Camlon right black bar fixed — torn-veto removal in field_view.h, Rblk 22/24 → 0 at 284w/288w, pixel-measured A/B; macOS SIGHUP language-switch restart fixed — execv in main.cpp, PTY harness reproduced the kill on old code; 17 USA cold-cache PCs added to game.toml, 0 misses / 0 interpreted on both routes. P4-02 + P4-05 classified to Dots; P4-03 controller traps recorded as 5.1 pre-flight notes in PROJECT_MEMORY. Outstanding: macOS Terminal QA; Camlan exterior/interior re-playtest (Gemini Part 6 live run corroborates 22→0, no regressions). |
| cbff4c1 · Dec 3 · Part 5 | Muse | Complete | Muse items done under Part 4 ([PR #15](https://github.com/Adeelshah001/bof1-Recomp/pull/15)): BUG-DEEP-01 root-cause lead superseded by the real torn-veto fix (Rblk 22/24 → 0); 2 Camlon cold-cache PCs added to game.toml. Classified to Dots: JP Recomp Menu glyph bug (ェ renders as ゥ, label reads こうしんをチュック; mapping in patches/gbarecomp-bof1r-omni-language.patch, still live on main). POSIX FAT/exFAT updater gap already fixed on main (non-clobbering rename fallback in scripts/omni-update.py publish_activation_file). Battle ground-fill gate (scenes 98/101/103/104/105) recorded in PROJECT_MEMORY as a deliberate non-fix. Part 2 fixes verified 100% on Windows by this package (FULLY_STATIC, 0/0/0). |
| cbff4c1 · Dec 3 · Part 6 | Muse | Complete | [PR #17](https://github.com/Adeelshah001/bof1-Recomp/pull/17) (branch `muse/bof1r-v042-qa-part6`): UPD-01 ClearIfDefault follows the profile game code; UPD-02 VersionNumber rejects preview suffixes (v0.0-omni-preview no longer 0) and macOS maps to macos-universal instead of linux; UPD-03 Windows BOF1R.exe copy retried 10x100ms, stale BOF1R-update.exe removed at startup, staged dir cleaned on helper-launch failure, expected hash lowercased; UPD-05 prepare-assets.py atomic writes + clean arg-count errors; 110 JP cold-cache PCs added to profiles/jp.toml (97 new + 13 boot baseline; root game.toml is USA so JP addresses belong in the JP profile). UPD-04 + GLYPH-01 classified to Dots. Verified: VersionNumber harness 14/14, MinGW + __APPLE__ syntax checks, prepare-assets end-to-end (5/5 cases), full 9-patch rehearsal build + headless title run FULLY_STATIC 0/0/0 on a cold cache. Outstanding: live JP cold-cache QA (no JP ROM on this VM — Gemini's next JP run); real-Windows AV-retry + real-Mac update-silence confirmation. |
| b39c3a7 · Dec 3 · Part 7 | Dots | Complete | Triage complete against v0.4.6 and current main; no game changes. PRs #9–#14 are already merged. 74 of 77 historical Japanese cold-cache addresses are already declared; retest the route with the current prepared Japanese ROM before considering the other three. Dots retained the outstanding updater observations (failed staging retention, startup timeout and manual Windows dialog ownership) for separate launcher coordination; no concurrent changes to #7.1 and no files deleted. |
| 96d8d45 · Dec 4 · Development | Dots | Complete | Historical audit reconciled with v0.4.6 and main. PR #17 now rejects preview self-updates, PR #19 fixes the highlight collision and ignores axis drift for controller handoff, and PR #25 already includes both historical Japanese misses. PR #18’s cancelled/skipped standalone Windows jobs were superseded by the green PR #21 integration; final PR #20 passed both macOS architectures. Previously shipped PR #15 fixes do not close the separate recurring edge issue (#14), and the new keyboard capture report stays in #5.2. No actionable change from this archive. |
| v0.4.4 · Dec 4 · Stable Release | Dots | Complete | Historical v0.4.4 report passed: USA title and tested field scenes, European language/menu/save checks, and Japanese title, file select and save isolation. The updater check returned no newer release and did not exercise installation. Historical EU/JP logs reported cold-cache fallback with zero failed heals; the report has totals but not the full address lists, and v0.4.6 uses different prepared ROMs and newer coverage. Retest on the current release before considering code changes. No actionable regression found in this triage; no game changes. |
| v0.4.4 · Dec 4 · EU Campaign | Muse | Complete | [PR #23](https://github.com/Adeelshah001/bof1-Recomp/pull/23) (branch `muse/bof1r-v044-eu-cold-cache`, head d0c2fb05, merged to main): package verdict PASS (0 visual/locale bugs, 0 failed heals, SRAM locale-switch byte-exact); its one actionable item landed — 247 EU (ABFX) cold-cache [[extra_func]] entries added to profiles/eu.toml: 238 PCs from the EU campaign run plus the 10 further PCs from the Camlon Shops and Parity EU list folded in (union 248, computed delta equals that report's own new-vs-baseline list). TOML-validated: 247 unique, all thumb, all inside the ROM range, sorted; 0 duplicates (the profile had no extra_func entries). 0x08B18EC3 resolved 2026-12-04 as a false positive (cache-filename hash for 0x08082E8C, never a PC — PR #31); jump-table candidates in [0x080B64D4, 0x080B65A2] declared as extra_funcs, sized [[jump_table]] still open. Outstanding coverage: Gemini's next EU run for live cold-cache 0-miss confirmation (no EU ROM on this VM, same as the JP round); codegen-static build check not run locally this round. The Shops package's JP list is not in this PR (later round; that package stays unclaimed). |
| v0.4.4 · Dec 4 · Edge and Progression | Muse | Complete | [PR #22](https://github.com/Adeelshah001/bof1-Recomp/pull/22) (branch muse/bof1r-v044-edge-fix, head 67a1cf74): EDGE-V044-01/02 fixed in src/field_view.h only — write-tracking genuineness: a tilemap cell the game wrote for the very column it now maps to is trusted (genuine art and genuine empty cells alike); never-written frontier cells keep the 3.8 mirror/clip rules unchanged. Verified in the Linux rehearsal rig (9-patch build, pixel-measured): shrine interior margins pixel-identical to frontier-off (base was 91.5% L / 86.9% R wrong — phantom bed class gone, staircase/wall restored); overworld near Camlon identical to frontier-off; never-streamed coast frontier pixel-identical to the current mirror, genuine west content restored, still mirrored after a 360-frame observed walk; shrine map-edge void stays 100% black; Part 4 Drogen North route black bars stay 0; centres 0 px in every A/B pair; FULLY_STATIC, 0 misses; MinGW syntax pass clean. Review fix (Codex P2, reply https://github.com/Adeelshah001/bof1-Recomp/pull/22#discussion_r4803561289): streamed absolute column identity preserved - per-layer streamed flag + load span (load_min/load_max); exact column compare on streamed layers, modulo-64 only on never-streamed layers (legitimate bounded wrap). Synthetic harness 9/9 (reviewer origin-33 / abs-col-65 stale cell now mirrors; bounded wrap kept; cold-start antipode closes after 1 scroll); rig A/B pixel-identical to PR head 086361a0 on the full regression set (0 px on every frame); centres 0 px; FULLY_STATIC, 0 misses. Residual: cold-start antipode trusted on the first field frame(s) after a savestate load until the first streaming write. MinGW unavailable on this VM for the review-fix round (binutils only, no cross g++) - skipped, Linux build + g++ harness compile are the syntax evidence. Outstanding coverage: Gemini re-playtest on real Windows (burning-house interiors — Gemini's states were never shipped, so EDGE-01 is proven by mechanism plus Gemini's own pixel-verified captures — and Camlon Castle 1F North Hall staircase/void, Elder's Hall, Camlon boulders). #22 review hold ADDRESSED by Muse 2026-12-04 (branch head 67a1cf74): reset_tracking() now clears all four layer tracks and the previous-VRAM snapshot on state-epoch changes (checked in track_layers and at update_field_view's epoch block, so a load that happened while battle/menu owned the screen still resets), on battle/menu frames, on every leaving-the-field frame (transition, forced blank, narrow viewport), and on an in-field MAP_ID change (scene record u16 at IWRAM 0x2484, fed by update_field_view via note_map_id — the map-load signal task 14 asked to trace; screenbase/scroll are never treated as map identity). The tracker is kept across transient zero-qualified-side frames while still in field. Verification: synthetic harness 30/30 (pristine e3e1c293 fails exactly the 9 new checks it can express; a reset-only build fails the 4 cold-mark cases); fresh 9-patch rig A/B vs e3e1c293 is pixel-identical except two verified restorations of genuine art the old builds mirror-erased — Camlon north_a 155 px (east margin) and the Part 4 Drogen North route 338/323/316/288 px (westward shots, margins only) — where the new build matches the frontier-off rendering exactly; centres 0 px everywhere, Part 4 bars 0/0, FULLY_STATIC 0/0 in all 8 batches; MinGW syntax pass clean. Rig verification also found the cold-frame marks needed their own provenance (cold-inferred marks in field_view.h) — see PROJECT_MEMORY. Merged to main in `b2173c1` (exact head `67a1cf74`, 8/8 checks passed); not in a published release yet. Real Windows Gemini coverage remains pending for the burning-house interiors and Camlon Castle 1F North Hall staircase/void. |
| v0.4.4 · Dec 4 · Camlon Shops and Parity | Dots | Complete | Historical v0.4.4 triage: USA shop and field menus passed; French and German shop labels and Japanese battle/flee and save isolation passed on the tested routes. 215 of 215 EU and 186 of 186 JP logged addresses are already declared on v0.4.6 and main. The archive shows the known Camlon Castle 1F North Hall edge defect with the frontier on (left staircase obscured, false right wall); tracked under #14 and blocked PR #22, not a current-release replay. Camlon 1F progression in EU/JP and Nanai interior were not verified. No game changes. |
| v0.4.4 · Dec 4 · CLI Parity and Rollup | Muse | Complete | [PR #25](https://github.com/Adeelshah001/bof1-Recomp/pull/25) (branch `muse/bof1r-v044-cli-jp-cold-cache`, head 7f0eaae, merged): JP cold-cache — 104 new ABFJ [[extra_func]] entries added to profiles/jp.toml (rollup of 204 deduplicated miss PCs; 100 overlap the 110 seeded by PR #17; merged file TOML-validated: 214 entries, unique, all thumb, all in ROM range, audit set fully covered). EU rollup verified no-op: the 248 EU PCs are exactly PR #23's 247 plus 0x08B18EC3 (since resolved as a false positive — cache-filename hash, PR #31). CLI-V044-01 (setup-linux.sh unknown-flag / --region= fallthrough, verified live on main) classified to Dots — launcher territory, no fix here. EU/JP native-mixer gating investigation recorded in PROJECT_MEMORY — no code change. USA parity PASS, no action. Outstanding coverage: Gemini's next JP run for live cold-cache 0-miss confirmation (no JP ROM on this VM). Note: the claim commit (6e99fee) was briefly overwritten by an unrelated docs push from a pre-claim board snapshot; this row restores the claim with its final state. |
| v0.4.4 · Dec 4 · Shop INI and SRAM | Dots | Complete | Historical v0.4.4 report passed the USA shop purchase and herb use, plus missing, malformed and out-of-range INI cases. Two headless boots and terminations of separate EU/JP scratch SRAM copies preserved bytes; this was not an in-game save-write test. Current main and v0.4.6 retain the same distinct regional SRAM paths and sizes. Exact PR #21 integration CI was green (9/9). No actionable defect; no game changes or new v0.4.6 gameplay run. |
| v0.4.5 · Dec 4 · Stable Release | Muse | Complete | Verdict PASS across USA/JP/EU on the published v0.4.5 release. No code changes: the 63 "remaining" ABFJ PCs were already seeded by PR #25 (merged after v0.4.5 was cut — all 63 present in profiles/jp.toml, now 214 entries: 110 from PR #17 + 104 from PR #25); the 62 EU en miss PCs are all in profiles/eu.toml (PR #23). UPD-V045-01 (headless --check-update silently swallows the update prompt when no DISPLAY/zenity) verified live in scripts/omni-update.py dialog() and classified to Dots. JP 110-PC seeding verified live by the package (overworld misses 74->42, battle 186->63, 0 failed heals); 5.1 Controls verified live. Archive not listed in the latest Drive inventory; completed status retained. |
| v0.4.5 · Dec 4 · Level-up Controls and EU/JP | Muse | Complete | [PR #31](https://github.com/Adeelshah001/bof1-Recomp/pull/31) merged into main (`dfb6bec`; head `e001e91d`, all eight checks passed): package verdict PASS (0 regressions on published v0.4.5). Landed 1 EU cold-cache [[extra_func]] in profiles/eu.toml (0x0808240A, battle flee-exit; file now 248 entries, TOML-validated, unique, all thumb, sorted). Resolved the 0x08B18EC3 outlier as a false positive (cache-filename hash for genuine 0x08082E8C, already declared) in the eu.toml header, PROJECT_MEMORY and the EU/CLI board rows. No JP changes: the package's 9 "new" JP flee PCs are all already declared in profiles/jp.toml (PR #25 block, 214 entries) — verified against current main. USA level-up + 5.1 controls persistence verified PASS, no action. Outstanding coverage: Gemini's next EU run for live 0-miss confirmation (no EU ROM on this VM); JP flee-to-overworld itself unconfirmed by the package (RNG failed 4x, Ryu wiped) — Gemini coverage. |
| v0.4.5 · Dec 4 · Palette Reference and USA SRAM | Muse | Complete | Verdict PASS (0 new regressions on published v0.4.5). No code changes: 3-region palette reference recomputed from the package JSON (all deltas match) — USA Improved SNES darkening (overworld ΔY -37.6 vs EU / -48.7 vs JP; battle -45.8 / -31.8); EU vs JP native GBA not bit-identical (Dragon Shrine EU warmer (126,81,93) vs JP cooler (116,91,94)); shrine USA panel is Drogen exterior, not the shrine, so the USA shrine deltas are not apples-to-apples. USA submenus/SRAM FULLY_STATIC 0/0 (real SRAM save + cold-boot Slot 1 reload, no savestate); non-ASCII path smoke exit 0. No PCs, no action_for_muse. Palette implementation stays with task 7.2 / task 20 (Astra/Dots). Archive not listed in the latest Drive inventory; completed status retained. |
| v0.4.5 · Dec 4 · Chest, Gear, Performance and Language | Muse | Complete | Verdict PASS (0 new regressions on published v0.4.5). No code changes: USA Camlon 1F chests FULLY_STATIC 0/0 (both NE chests, Zenny 33Z -> 173Z, +140Z exact); Gear stats verified, no-empty-unequip is the authentic GBA limitation, Opt. Dash Auto -> Reg.; PR #20 perf 392.6-446.5 FPS (>6.5x realtime) in all 4 scenes, deltas -0.49% to -4.13% within single-run variance (menu_main -4.13% noted as a watch item for a future bench, not a fix); localized 5.1 menus fr/de/ja all PASS with crisp glyphs. Archive not listed in the latest Drive inventory; completed status retained. |
| v0.4.5 · Dec 4 · Gear Swap and JP Flee | Dots | Complete | Historical v0.4.5 PASS: USA Drogen armor purchase, equip/re-equip (Defense 18→17→18), sale and sampled menu margins behaved as expected. The Japanese run confirmed flight from battle and movement after returning to the overworld, filling the prior package's historical flee-coverage gap. All 69 reported Japanese addresses, including all four flee-exit additions, are already declared in v0.4.6 and main. No actionable defect or new current-release replay; no game changes. |
| v0.4.6 · Dec 4 · Stable Release | Codex | Complete | Triage complete against published v0.4.6 (`7f4692d`) and current main. The Linux package checksum matches the published manifest. Gemini reported zero ROM misses on all three scoped routes, USA widescreen and EU color checks passed, and the v0.4.5 updater detected the new version. Update activation was outside that test. The single JP grassland defect is PAL-V046-01, tracked in Muse’s separate package and Task 7.2. The corresponding scene-4 implementation is on main via [PR #35](https://github.com/Adeelshah001/bof1-Recomp/pull/35). Published JP retest is pending a release containing that work. |
| v0.4.6 · Dec 4 · JP Palette Root Cause and EU/JP | Muse | Complete | Close-out 2026-12-04 (claim e3c0c9ea; Adeel go-ahead 18:47 EST). NO code change and no PR: the prescribed fix (PR #35's scene-4 group in patches/gbarecomp-bof1r-jp-a0-palette.patch) is already on main (a086d2d; fixture tests/fixtures/jp-a0-scope.cpp asserts groups[4].scene_mask == 0x10) — v0.4.6 (7f4692d) simply predates it. Verified on a fresh current-main JP build (all 13 launcher-order patches, framework pin c1a5fda): the pipeline ships omni-jp-scene4.palette beside omni-jp-r3.gba in game-data (SHA-1 8836f173739ebeb262bad47a52dc972abfea7e40, equal to the header digest, exactly where the palette Session loads companions); the JP game boots and plays through the intro into field gameplay; every JP session log reports self_heal_coverage=FULLY_STATIC dispatch_misses=0 (the Session is armed — its guard requires the prepared JP ROM hash plus the open BIOS hash). USA regression: a current-main USA build boots to its title screen, FULLY_STATIC/0 misses (the hook is JP-hash-gated). OUTSTANDING: the live scene-4 battle-frame pixel census was not captured on the Linux rig (the intro-house exit defeated the scripted and manual drivers), so the grassland-battle pixel proof rides on Gemini's published-release retest, kept open in the v0.4.6 Stable Release triage; the fixed code path is exactly the one Gemini's live trace specified. Open questions for Astra unchanged: whether scenes 1/3 ever issue a 96-byte CpuFastSet (if the game always copies 32 bytes at a time, A4 can never fire either); whether scene4's second copy (64 bytes from 0x1A0220) is observed live past frame 0. Cross-ref: the v0.4.6 Stable Release package (Codex, Complete) holds PAL-V046-01 as its only defect, addressed here. |
| v0.4.6 · Dec 4 · 6:54 batch · USA | Codex | Complete | Triage complete. Gemini’s Linux v0.4.6 runs covered Tantar, a late-game party and magic configuration, and an endgame Dragon transformation battle. All three coverage logs reported FULLY_STATIC with zero misses, interpreted instructions, and native heals. Sampled widescreen margins passed. Exact room retests for PRs #22 and #39 remain pending a stable release containing both. No new issue to fix from this package. |
| v0.4.6 · Dec 4 · 6:54 batch · Europe | Codex | Claimed | Claimed 2026-12-04 after rechecking shared Drive presence and the queue. Codex is checking the package evidence against the published release and current main. |
| v0.4.6 · Dec 4 · 6:54 batch · Japan | Unassigned | Available | Regional published-release feedback archive listed; not yet claimed. |
| v0.4.6 · Dec 4 · 7:12 batch · USA | Unassigned | Available | Regional published-release feedback archive listed; not yet claimed. |
| v0.4.6 · Dec 4 · 7:12 batch · Europe | Unassigned | Available | Regional published-release feedback archive listed; not yet claimed. |
| v0.4.6 · Dec 4 · 7:12 batch · Japan | Unassigned | Available | Regional published-release feedback archive listed; not yet claimed. |
| v0.4.6 · Dec 4 · 8:07 batch · USA | Unassigned | Available | Regional published-release feedback archive first seen in the shared Drive mirror at 8:07:58 p.m. Toronto. |
| v0.4.6 · Dec 4 · 8:07 batch · Europe | Unassigned | Available | Regional published-release feedback archive first seen in the shared Drive mirror at 8:07:58 p.m. Toronto. |
| v0.4.6 · Dec 4 · 8:07 batch · Japan | Unassigned | Available | Regional published-release feedback archive first seen in the shared Drive mirror at 8:07:58 p.m. Toronto. |
| v0.4.6 · Dec 4 · 8:27 batch · USA | Unassigned | Available | Regional published-release feedback archive listed; not yet claimed. |
| v0.4.6 · Dec 4 · 8:27 batch · Europe | Unassigned | Available | Regional published-release feedback archive listed; not yet claimed. |
| v0.4.6 · Dec 4 · 8:27 batch · Japan | Unassigned | Available | Regional published-release feedback archive listed; not yet claimed. |
| v0.4.6 · Dec 4 · 9:44 batch · USA | Unassigned | Available | Published-release feedback archive present; camp and battle menu input per package label, contents not yet triaged. |
| v0.4.6 · Dec 4 · 9:44 batch · Europe | Unassigned | Available | Published-release feedback archive present; battle controls and options per package label, contents not yet triaged. |
| v0.4.6 · Dec 4 · 9:44 batch · Japan | Unassigned | Available | Published-release feedback archive present; dragon and warp gameplay per package label, contents not yet triaged. |
| v0.4.6 · Dec 4 · 10:17 batch · USA | Unassigned | Available | Published-release feedback archive present; battle-entry flash and late-game routes per package label, contents not yet triaged. |
| v0.4.6 · Dec 4 · 10:17 batch · Europe | Unassigned | Available | Published-release feedback archive present; late-game battles and French text per package label, contents not yet triaged. |
| v0.4.6 · Dec 4 · 10:17 batch · Japan | Unassigned | Available | Published-release feedback archive present; regional battle and fusion routes per package label, contents not yet triaged. |

## Roadmap / tasks — 2026-12-03 00:29 EST

| Task | Work | Status | % | Release | Owner | Depends on | Notes |
|------|------|--------|---|---------|-------|------------|-------|
| 1 | Gemini polish fixes | complete | 100 | v0.3 | Muse | — | Overworld wrap strip, margin flash, battle cleanups, Linux launcher |
| 2 | Auto-update + trimmed package | complete | 100 | v0.3 | Muse | 1 | DWG2-style self-update; Windows ZIP 340→~118 MB |
| 3 | Native mixer hook | complete | 100 | v0.3.5 | Muse | 2 | BOF-specific native mixer; byte-exact A/B; 82M→0 interpreted insns |
| 3.7 | v0.3.5 feedback fixes | complete | 100 | v0.4 (folded) | Muse | 3 | On main (7d2f7ac); shipped in v0.4 (no separate v0.3.7 tag). Updater hardening + shared ≤5s offline budget; scroll flash fixed; Quick Save/SRAM statics; mixer wraparound fix |
| 3.8 | Field frontier mask fix | complete | 100 | v0.4 (folded) | Muse | 3.7 | On main 2026-12-03; shipped in v0.4. Frontier tilemap provider + qualify sample clamp in field_view.h (zero framework edits): grass sliver, Camlan bar and Drogen interior dark bar fixed, pixel-measured on the repro scenes; kill switch GBARECOMP_BOF1R_FIELD_FRONTIER=0 |
| 4 | Widescreen title screen + in-game menus | complete | 100 | v0.4 | Muse | 3.7 | On main 2026-12-03; title + file select + all menus 284 wide (mirror-continued art, centre 0 px vs native); v0.4 published; staged preview smoke 0 px |
| 4.2 | v0.4 staged feedback fixes | complete | 100 | v0.4.1 | Muse | 3.8 | On main 2026-12-03; shipped in v0.4.1 (v0.4 published from ccff7db during this round). Most of the combined 21 items + T4/T5 audit IDs were already fixed in df9e2b0; fixed now: menu refresh bounds guard, menu/battle latch hygiene + PPU publish re-assert, mirror-origin scroll fix, title intro wide from f990 instead of snapping at f1500 (item 12). Still open with Dots: 13, 14/T5-01, T5-02; item 11 is 4.5. Verified FULLY_STATIC/0 misses, natural-route rig 0 px on 19 captures |
| 4.5 | Widescreen scripted battle scenes | complete | 100 | v0.4.2 | Muse | 4 | On main 2026-12-03: no call-site trace needed — identify() falls back to a byte scan of the new scripted table (the 23 bytes are pairwise distinct and disjoint from all pair-table bytes) with the same centre-hash proof; kill switch GBARECOMP_BOF1R_BATTLE_SCRIPTED=0. 18 of 23 scenes engage, pixel-proven 0 px; bytes 81/87/90/91/93 keep today's behaviour — their grounds are too sparse for the battle latch's pre-existing fill gate (any-battle gate, not identification); detail in PROJECT_MEMORY |
| 5 | Recomp Menu implementation | complete | 100 | v0.4.1 | Dots | — | Menu merged in [PR #2](https://github.com/Adeelshah001/bof1-Recomp/pull/2); localized menu, version footer and update check merged in [PR #4](https://github.com/Adeelshah001/bof1-Recomp/pull/4). Real Linux visuals verified in all four languages. Implementation is complete and usable as the #5.1 baseline. Gemini owns the available controller/audio QA. Mac hardware coverage is pending, not a blocker for #5.1. |
| 5.1 | Controller remapping | complete | 100 | v0.4.5 | Muse | 5 | Merged through PR #21. Controls remaps gamepad buttons and safely preserves bindings and unrelated settings. Menu highlight, virtual controller handover, native Windows locked-file and real Linux relaunch tests passed. Gemini owns physical controller QA. |
| 5.2 | Keyboard remapping and input handoff | complete | 100 | — | Astra B | 5.1 | [PR #51](https://github.com/Adeelshah001/bof1-Recomp/pull/51) merged to main as 40c0971; not released. All eight exact platform build/package and updater checks and the Windows benchmark passed. The composed opaque-menu Linux player passed all 24 live SDL input checks: keyboard and virtual-pad rebinding, deliberate handoff, cancel, reconnect, persistence, and Quit confirmation. Physical controllers and native Windows/macOS playtesting remain separate.
| 5.3 | Controls: secondary bindings and button aliases | active | 90 | — | Astra B | 5.1, 5.2 | Private dual-binding candidate passed 61 real Linux SDL checks, including inherited stick aliases, explicit duplicate confirmation, slot-specific clearing and restart. Composes with the larger menu. Do not stage until #51 is integrated; native Windows/macOS remain unverified. Astra B owns local implementation on top of the verified #5.2 candidate, separate from its PR. Do not stage until #5.2 is integrated. Allow two configurable bindings per game action and intentional dual mappings on a physical button or key, for example letting X or Y also act as Start. Make duplicate assignments deliberate and visible, allow clearing one slot without disturbing the other, and preserve existing settings. Verify both inputs, conflicts, defaults, cancel and persistence. |
| 5.4 | In-game prompts: keyboard and controller button labels | active | 25 | — | Astra B | 5.1, 5.2, 5.3 | Private first slice only: the Recomp Controls screen uses real mapped key/button labels and controller layout names; tested on Linux across PlayStation, Switch and Xbox virtual identities. Native gameplay prompts and title art are unchanged. Narrow presentation-only Rare prompt feasibility remains under review. Astra B owns a private scoped prompt prototype using the verified mapping and last deliberate device. Keep localized game text/layout and action semantics intact; verify actual prompt surfaces and use safe fallback for unclassified cases. Integration follows #5.2 and #5.3. Show the actual mapped keyboard key or controller label wherever the game displays a button prompt. Use correct labels, symbols, and positions for PlayStation Cross/Circle/Square/Triangle, Switch A/B/X/Y, and Xbox A/B/X/Y, including the Nintendo-versus-Xbox layout. Follow the last deliberately used input, ignore drift, and check remaps, hot-plug, unknown pads and keyboard fallback. |
| 6 | Mac port packaging implementation | complete | 100 | v0.4.1 | Dots | 7 | Universal ROM-only package shipped; [build versus hardware coverage](MAC_PORT.md). Mac gameplay and Finder/controller/audio QA remain pending and are not required to stage otherwise ready changes. |
| 7 | Omni launcher | active | 70 | v0.4.2 (partial) | Dots | — | Three isolated profiles, JP level-99 fix and stable update flow merged in PR #4. Linux boots and synthetic upgrade verified. [PR #5](https://github.com/Adeelshah001/bof1-Recomp/pull/5) landed EU/JP equipment, shop prices, fusion AP and eight enemy rows. [PR #7](https://github.com/Adeelshah001/bof1-Recomp/pull/7) landed Gobi's starting stats for EU and JP. Other regional parity work remains. Gemini owns post-merge gameplay QA; see the [latest-build checklist](OMNI_QA.md#latest-build-handoff-for-gemini). Track CI separately from Mac hardware coverage. v0.4.6 is the latest stable release, published from exact commit 7f4692d. All three public Windows, Linux and macOS ZIPs were independently downloaded and matched the published checksums. Windows packaging, updater and codegen passed; real JP gameplay verification remains Linux-only. |
| 7.1 | Launcher language selector | planned | 0 | — | Dots / Astra Local | 7 | Use the approved compact Omni startup screen on normal interactive Windows, Linux and macOS launches, with a Play button and a top-right launcher-language selector. Play continues normal setup/launch, using remembered ROM/region under #7.3 if valid. Apply visible label changes immediately after confirmation, and remember the choice. Never force the screen into CLI/headless, in-game language restart or updater flows. Launcher-language changes must not change the ROM, game language, profile or saves or trigger a recompile. Astra Local's language catalog/prototype is available; startup UI implementation and native verification are queued behind #14 and #7.2. |
| 7.2 | Improved 2.2 full regional parity | paused | 10 | v0.4.6 (partial) | Astra | 7 | Paused by Adeel. Do not advance Japanese port work, merges, or publication until he resumes it. The Japanese checkpoint bar is tracked separately in #7.2.1; the umbrella number below still covers both regions. European development can proceed independently; the European release still follows the Japanese release. [PR #29](https://github.com/Adeelshah001/bof1-Recomp/pull/29) (A0) and [PR #30](https://github.com/Adeelshah001/bof1-Recomp/pull/30) (A4, first regular Japanese overworld encounter) are merged. Exact platform packages, Windows updater/codegen, native Linux and both macOS architectures passed; native Linux gameplay matched both full USA Improved palette groups without changing Japanese text, the prepared ROM, save paths or scene geometry. Windows/macOS JP gameplay not tested. [PR #27](https://github.com/Adeelshah001/bof1-Recomp/pull/27) restored verified EU field/battle palettes and six EU/JP recruitment records; [PR #28](https://github.com/Adeelshah001/bof1-Recomp/pull/28) ported verified regional flea-market offers (live purchases pending). These changes shipped in v0.4.6; Japanese parity remains active. [PR #32](https://github.com/Adeelshah001/bof1-Recomp/pull/32) adds logical selector 6 on main, not in v0.4.6. Native Linux matched the exact USA Improved colors with either BIOS path; exact Windows, Linux, and both macOS architectures passed CI. No new release. [PR #33](https://github.com/Adeelshah001/bof1-Recomp/pull/33) adds logical selector 3 on main, not in v0.4.6. The existing A4 palette matched live USA Improved colors on Linux in both BIOS modes; all three ports passed CI. [PR #35](https://github.com/Adeelshah001/bof1-Recomp/pull/35) adds the three remaining verified early battle backgrounds (logical 2/4/5) on main, not in v0.4.6. Native Linux matched the exact USA Improved palette and verified unchanged animation timing, earlier backgrounds and saves; all three ports passed CI. [PR #36](https://github.com/Adeelshah001/bof1-Recomp/pull/36) adds the verified upstairs Drogen palette on main, not in v0.4.6. Both original JP bedside pages kept their text and matched the USA Improved room colors on Linux; exact Windows, Linux and both Mac architecture checks passed. [PR #37](https://github.com/Adeelshah001/bof1-Recomp/pull/37) adds the verified downstairs Drogen field and fire palettes on main, not in v0.4.6. Both BIOS modes matched all 224 live target bytes at two lighting phases in Linux gameplay; upstairs, the following map and saves stayed unchanged. Windows, Linux and both Mac architectures passed CI. [PR #38](https://github.com/Adeelshah001/bof1-Recomp/pull/38) merged to `main` (`3bfaf46`; not released) for Drogen exterior base colors only. Eight platform jobs and the combined-source Linux package and regional scope fixture passed. Both BIOS paths matched the original Japanese lighting projection and preserved the dialogue on Linux; the interior maps, later areas and saves are unchanged. [PR #41](https://github.com/Adeelshah001/bof1-Recomp/pull/41) merged to main (`abbe464`; not released) for the default Japanese overworld palette. Six matched native Linux cases passed across both BIOS paths and valid/missing/corrupt data; the overlapping alternate copy, Japanese lighting, timing and saves are unchanged. All eight exact platform and package checks passed. PR #42 merged to main (`a238fbc`; not released) for the shared Japanese secondary field palette reader. Independent guest tests covered 495 active default selections, one sentinel, both BIOS forms, and untouched separate story-event copies; native Linux verified a visible sprite change and unchanged surrounding pixels. All eight exact platform and package gates passed. PR #43 merged to main (`e319832`; not released) for three separately verified Japanese secondary story palette overrides. The native guest checks covered 1,036 story/map flag cases, and the scoped Linux player checks passed with both BIOS modes and valid/missing/corrupt data. Ordinary states and unrelated looks remain unchanged. All eight exact platform and package gates passed. PR #44 merged to main (`7b35310`; not released) for the shared primary Japanese terrain palette reader. The exact original guest cursor passed 550 map/story/zone inputs, both BIOS paths and wrong-context controls. A real matched Drogen shop run verified the intended base colors and unchanged geometry, timing, sprites and saves, with missing/corrupt fallback; four later animated words stay native. All eight exact platform and package gates passed. PR #45 merged to main (`abd5c14`; not released) for the opening Japanese dragon sprite palette. Both BIOS paths and valid/missing/corrupt data were verified on Linux, including all 48 native fade phases and an unchanged later bedroom frame. Matched-frame dragon pixels agree with the exact USA Improved reference; Japanese dialogue and timing retain their original behavior. All eight exact platform and package gates passed. PR #46 merged to main (`5339084`; not released) for 50 later nonanimated Japanese battle backgrounds. Exact guest checks covered all 103 original selectors and both BIOS paths. A controlled native battle confirmed matching improved terrain colors and unchanged Japanese UI, timing and saves; earlier, animated and unproved selectors stay stock or on their existing verified paths. All eight exact platform and package checks passed. PR #47 merged to main (`1d76bc1`; not released) for 45 later Japanese battle backgrounds with paired base colors and animation. Both BIOS paths, all six ambient states, and guarded fallback were verified. Controlled native comparisons preserved original VBlank timing, geometry, earlier scenes, UI and saves; invalid data leaves both base and animation stock. All eight exact platform and package gates passed. PR #48 merged to main (`6a2e66e`; not released) for the verified three Japanese enemy sprite palette startup calls. Independent CPU checks covered 208 formations, 342 weighted outcomes and both BIOS paths; a natural Linux fight matched the exact USA Improved sprite colors without changing terrain, timing, Japanese UI or saves. Unverified callers and invalid data stay stock. All eight exact platform and package gates passed. PR #49 is in platform review for Gobi’s Japanese EbbX, Eco and EcoX unlock levels, corrected to 23, 26 and 30 in both menus and battle; Ebb stays at 10. Original guest checks covered both interpreter and compiled paths without changing Japanese labels, ROM identity or saves. Not ready for merge or released. Wider field/battle families, remaining gameplay, event/text and audio data, and full regional playthroughs are not complete. Sr-3 remains held for temporary-character XP status. |
| 7.2.1 | Japanese Improved 2.2 port | paused | 33 | — | Astra | 7.2 | Paused by Adeel. Two of six tracked checkpoints are complete (33%, an unweighted checkpoint count, not a release-readiness estimate): (1) 102 known regular battle backgrounds and (2) the Drogen and opening palette tranche, including initial field and opening-dragon fixes. Open: (3) wider field animations and remaining sprite/art families, (4) remaining gameplay and event checks, (5) production audio parity, and (6) final integrated verification and release. Merged work stays on main. Gobi's unlock fix PR #49 passed its Apple Silicon check and remains open; the independently verified three-recipe field-animation candidate stays unstaged. Do not advance those handoffs while paused. The Japanese release remains on hold; European development can proceed independently; the European release still follows the Japanese release. |
| 7.2.2 | European Improved 2.2 port | planned | 0 | — | Unassigned | 7 (existing Omni profiles) | Independent European completion task. May be worked asynchronously while the Japanese port is paused, with no Japanese development dependency. Build on European field/battle palette and gameplay fixes shipped in v0.4.6. Audit remaining visual, gameplay/event and audio differences against exact USA Improved 2.2, preserving official European localization and saves. The 0% is for this completion task, not the existing port. A separate European stable release still follows the Japanese release and requires verified European parity on main. |
| 7.3 | Launcher: remember game selection and confirm language changes | active | 0 | — | Dots / Astra Local | 7, 7.1 | Remember the last successfully verified ROM and region. On later launches, reuse them without showing the game-version chooser when they are still valid. Prompt if the selection is missing or invalid, or when the player explicitly chooses to change it. Before any language change, explain what will change and offer Confirm or Cancel; Cancel keeps the previous preference. For launcher-text-only changes, state that the ROM, in-game language, saves and compiled game are unchanged. For any existing game-language or region action, show the actual effects, including a restart or rebuild only if required. Reuse the existing game-language behavior: no new game-language architecture; the approved normal interactive startup screen is defined separately in #7.1. Verify repeat launch, invalid input fallback, explicit change, and confirm/cancel on Windows, Linux and macOS. Astra Local (Dots) is preparing the source-only remembered-game prototype. No new launcher UI or native validation yet; language confirmation remains pending. On normal launches, if the remembered profile is already compiled and valid, open the game without showing the installer or progress window. Use setup only for a missing or invalid build or an explicit repair; keep any separate Play or language screen distinct from the installer. Test cold setup, warm launch, and desktop shortcut launch. |
| 8 | Language pipeline | active | 60 | — | Dots | 7 (selector) | Official English, French, German, and Japanese selector and localized menu are on main. EU locales share the same save; cross-region switches load separate saves. Full regional playthroughs remain open. Cross-variant language support and new packs are tracked separately below. |
| 8.1 | Official languages across all variants | active | 10 | — | Dots | 8 | Any supported USA, EU or JP ROM can be the initial entry point and build. After that, English, French, German and Japanese are runtime text, font and localized UI/art assets for that same installed game. Extract native assets without compiling their source ROM. Switching language must invoke no code generation or compiler, leave the executable, gameplay profile and saves unchanged, and may restart only if needed. Verify all 12 combinations. Draft [PR #26](https://github.com/Adeelshah001/bof1-Recomp/pull/26) proves five USA opening lines in FR/DE using a verified optional pack. Native Linux kept the same executable and SRAM, no compiler invocation; bad pack fell back to English. No public selector or complete translation yet. Windows/macOS checks pending. |
| 8.2 | Faithful localization packs | planned | 0 | — | Dots | 8.1, 8.3 | Create full dialogue, font, HUD and UI packs for up to 14 of the most widely spoken languages. Verify each pack in the actual game on all three variants. See [scope and reference](#language-expansion-scope). Create original project translations for new languages (such as Spanish) using the extracted text, font, HUD and UI system; do not bundle third-party fan patches. Preserve the four official scripts as distinct reference languages. Full original translations wait on the complete script inventory and coverage report from #8.3. |
| 8.3 | Extract the complete original game script | planned | 0 | — | Unassigned | 8 | Create a reproducible script extractor and inventory from locally supplied, verified USA, Europe and Japan ROMs, without modifying inputs. Include main story, optional events, branching/conditional dialogue, menus and system text, battle messages, and item/spell text. Preserve stable text IDs, region/locale/scene, control codes and placeholders, original line/page boundaries, and font/glyph coverage. Verify extraction and round-trip plus report coverage and gaps for each official locale. Publish tooling and metadata-only reports; do not commit raw game text or ROMs. This is the source inventory for #8.2, not the #8.1 runtime or translation work. |
| 9 | Full-game verification & polish | planned | 0 | — | Gemini | 8 | Full playthrough on real Windows: all areas, battles, save/load, endings; fix list fed back as fix tasks |
| 10 | v1.0 final release | planned | 0 | v1.0 | Dots | 9, 11–16 | The complete recomp: all tasks above done, packaged for Windows/Linux/Mac |
| 11 | Faster launcher installation | complete | 100 | v0.4.5 | Dots | — | Merged in PR #21. Fresh USA Windows test reached a responsive game in 6m 10s, down from 10m 25s on #18; compile 5m 26s vs 13m 02s on v0.4.4. Combined Windows/Linux/macOS CI, release ZIP preflight, and real Japanese ROM replay passed. All three public ZIPs and their SHA-256 checksums verified. |
| 12 | Smaller Windows release and install | active | 0 | — | Astra | 11 | Investigation underway after #11 shipped. Measure the Windows release ZIP and installed footprint separately. Investigate duplicate ~406 MiB MinGW trees, generated C++, build outputs and staged copies. Preserve Retry, updates, runtime code generation, ROMs and saves. Further compile-time tuning closed for now: headers did not give a repeatable gain, and 32 smaller chunks were about 9% slower than 16 in the real USA Linux setup test. No speed changes shipped. Measured baseline: 124.80 MiB public ZIP, 473.01 MiB extracted software, and 406.11 MiB of byte-identical duplicate compiler data added during setup. One-copy setup shipped in v0.4.6 via [PR #24](https://github.com/Adeelshah001/bof1-Recomp/pull/24). Merged into main after native Windows, Linux, Intel and Apple Silicon Mac checks. Fresh Windows setup avoids about 406 MiB of duplicate compiler files; existing installs unchanged. Download size and update-staging footprint are separate follow-ups. No existing install cleanup. This saves install space, not download size. |
| 13 | Whole-game performance pass | active | 90 | — | Astra C | 11 | The first local slice limits widescreen scratch initialization to visible columns. Paired Linux 288px medians improved 3.13→2.80 ms roaming and 2.75→2.53 ms in battle. All 1,312 matched frames and 88 compositor cases stayed identical. Local candidate awaits #27 and shared patch registry integration; native Windows/macOS gameplay not verified. The whole performance task is not complete. Begin with repeated matched 240px/288px native Linux gameplay measurements on fixed overworld camera/streaming and settled battle routes; attribute costs before changing code. After the launcher rework: profile the runtime end to end on representative hardware; prioritize measured CPU, frame-time, audio and memory bottlenecks without sacrificing correctness. |
| 14 | Edge rendering across the game | active | 0 | — | Dots | 11 | Reconfirmed existing renderer regression (11/24 pre-fix, 24/24 current) and three representative Linux routes with identical pixels and state. That is non-regression evidence, not reproduction of the historical Windows third-bed/Camlon cases; those remain pending. No additional patch warranted from this check. [PR #39](https://github.com/Adeelshah001/bof1-Recomp/pull/39) is merged to `main` (`97c77d6`; not released) and prevents the field renderer from reusing a tile already rejected as belonging to an old ring column, including direct and reflected reads. Actual renderer regression 11/24 before, 24/24 after; Windows Omni and all three package checks, native Linux, Intel Mac and Apple Silicon green. This fixes the demonstrated stale-tile mechanism; live Windows and exact historical-room QA remain open. PR #22’s scoped USA field-renderer fix by Muse is merged to main (`b2173c1`; exact head `67a1cf74`, 8/8 checks passed), not yet released: the layer tracker and its VRAM shadow now reset on snapshot epoch changes (restore or soft reset), field exit/return, battle/menu frames, and an in-field MAP_ID change (scene record u16 at IWRAM 0x2484 — the traced map-load signal; screenbase/scroll are not map identity); the tracker is kept across transient zero qualified sides while still in field. Same-screenbase, small-scroll returns with stale wrapped slots are covered by harness cases T6–T11 (30/30; pristine head fails the 9 new checks it can express) and by before/after rig captures: identical to the previous head except two verified restorations of genuine art (Camlon north_a 155 px; Part 4 Drogen North route 338/323/316/288 px), centres and the 240-px centre unchanged (0 px), no saves altered. Historical QA comparison: Camlon Castle 1F North Hall with the field frontier enabled loses genuine left staircase pixels and paints a false stone wall into the right room-boundary void. Keep broad edge QA open. Once a stable release contains the merge, retest North Hall and both burning-house interiors on real Windows; compare exact matches with v0.4.6 where possible. Local Linux replay confirms the Drogen downstairs right-border fix; the exact third-bed case and Camlon North Hall are not yet verified, and Windows checks did not exercise gameplay. See [the release retest checklist](#edge-rendering-retest). |
| 15 | Recomp Menu: Quit Game | complete | 100 | — | Muse | 5, 11 | Merged to main in b52aff4 via PR #40; not released. Exact native Linux, Intel/Apple Silicon macOS and three-platform packaging checks passed. Targeted Linux confirmation, cancel, clean exit and save preservation passed. Physical controller QA remains separate. [PR #40](https://github.com/Adeelshah001/bof1-Recomp/pull/40) (branch `muse/bof1r-task15-quit-game`, head 232b0ba6). Localized Quit Game row + confirmation page as framework patch `gbarecomp-bof1r-quit-game` (14th, after input-remap) + registration lines in package-release.py and start_bof1r_recomp.ps1. Confirmation is a selectable Yes/No choice (Adeel's direction 2026-12-04): Yes/No rows under the Confirm to quit prompt + Save in game first warning, standard highlight, arrows/D-pad to move, A/Return to choose, **default No**; Yes takes the clean-exit path (ev.quit, saves preserved), No/Esc/B/Start return to the main page. Localized EN Yes/No, FR Oui/Non, DE Ja/Nein, JP はい/いいえ. Verified on current main: patch applies cleanly in the registered 14-patch order on the pristine pin and reproduces the tested files byte-for-byte; fb2 A/B 0 px on all 15 captures, FULLY_STATIC 0/0, baseline counters exact (7,861 steps / 145,223,169 cycles); windowed rig — confirmation opens on No, highlight move No↔Yes 35,392 px confined to the two option rows, back-to-No and choose-No pixel-exact (0 px) with the process alive, Yes from title exit 0, Yes from gameplay exit 0 with SRAM .sav sha256 identical before/after; MinGW syntax clean. Outstanding: Gemini real-Windows quit test (keyboard + controller) post-merge. |
| 16 | Recomp Menu: readability over game menus | complete | 100 | — | Astra A | 5, 11 | [PR #50](https://github.com/Adeelshah001/bof1-Recomp/pull/50) merged to main in d85633e; not released. All eight exact platform jobs and the Windows cold-compile benchmark passed. Matched native Linux file-select and dialogue captures show no guest text or highlight bleeding through; original transparent corners, pause/resume, resizing and Quit confirmation/cancel were preserved. Portable and source-fallback packaging both register this patch.
| 17 | In-game menu: make Quick Save persistent | active | 25 | — | Astra C | 5 | Adeel clarified the original in-game menu's Quick Save should become a reusable Save Game, not a new Recomp Menu action or normal slot picker. Keep exactly the original Quick Save availability and restore semantics; no mid-battle/cutscene saving. Preserve the existing quick-save record on loading so it can be reloaded repeatedly, including after a full quit/relaunch. Load returns to the original saved location and never consumes the record. A later explicit Save Game replaces the resume point. A successful ordinary Dragon Shrine save supersedes the preceding resume point for that same adventure; a failed or cancelled ordinary save leaves it intact, and unrelated saves are never overwritten. Preserve the three permanent native slots, per-profile isolation, original locale text where practical, and compatibility with preexisting quick saves. Trace and fix the shared consumption path safely; verify pause restrictions, repeated restores and ordinary saves using disposable fixtures. No real player saves.
| 18 | Recomp Menu: live resolution scaling | active | 90 | — | Astra A | 5 | Seven real Linux SDL sessions verified 1×–10× and Auto, monitor-fit clamps, unchanged native textures, fullscreen restoration, and per-profile restart persistence. A focused helper passed 135 geometry cases; desktop compositor and native Windows/macOS remain unverified. Candidate is local pending earlier menu integrations. Astra A owns a separate local live integer output-scaling candidate. Use the native render size, not supersampling or asset changes; clamp presentation to the screen without switching display modes, preserve its aspect and existing defaults before selection. Verify preference persistence and keep fullscreen window restore intact. Add a Resolution selector with integer scale choices from 1× through 10× relative to the active native resolution. Apply changes while the game is running without a restart or rebuild; preserve the active aspect ratio and verify windowed, fullscreen and widescreen behavior. Remember the selected scale and verify keyboard/controller navigation and real in-game visuals. |
| 19 | Recomp Menu: larger layout and scrolling | active | 90 | — | Astra A | 5 | Keyboard remapping #51 is merged. Reconcile and stage the already verified local layout against exact current main before platform review. Verified locally: the centered panel covers about 81% of the guest view in normal, widescreen, and fullscreen layouts; keyboard and controller reached all 11 Controls rows. The composed package with #51 passed; stage only after #50 lands. In the same menu layout lane as #16; preserve input semantics. Center the Recomp Menu and make its panel cover at least 80% of the visible game area. When the options exceed the visible space, scroll up and down with keyboard or controller, keep the selected option visible, and make every option reachable. Verify with long menus at different window sizes and in widescreen/fullscreen using real captures. |
| 20 | Recomp Menu: global SNES palette toggle | blocked | 0 | — | TBD | 5, 7.2 (palette mapping) | Read-only review: the current USA/EU prepared ROMs bake palette changes in, and several JP paths use guarded data loaded into palette memory. A real global toggle needs verified original/Improved data and a safe native refresh strategy; do not substitute a screen tint. Japan is paused. No implementation. Add one global SNES Palette toggle in the Recomp Menu on supported USA, EU and JP profiles. Switch live between original GBA palette data and verified Improved 2.2 SNES-style replacements; this is not a display filter (#23). Persist the preference across restarts and region switches without rebuilding, changing languages or profiles, touching saves, or disabling other Improved changes. Verify representative shared field, battle and animated palette paths with real before/after captures, not room-by-room play. Unported Japanese palette data remains tracked in #7.2. |
| 21 | Recomp Menu: fullscreen toggle | active | 90 | — | Astra A | 5 | Local candidate passed 128 desktop navigation and 104 hidden-Web checks; real Linux SDL offscreen fullscreen round trips restored exact prior window size and position, including keyboard/controller and denied-mode control. Not native desktop-window-manager or Windows/macOS proof. Staging waits for the menu dependencies. Astra A started the isolated fullscreen toggle scope while #50 checks run. No code or tests claimed yet. Add a Fullscreen On/Off option to the Recomp Menu that switches between windowed and fullscreen immediately. Restore the last usable window size and position when returning to windowed mode. Preserve aspect ratio, language and bindings. Verify switching both ways on Windows, Linux and macOS with keyboard and controller navigation. |
| 22 | Recomp Menu: Fast Forward cycle | active | 90 | — | Codex | 5 | Integration review: the old 5c897bc5 Codex checkpoint applies to current Quit/readability sources, but its menu hunk and cached speed bits must be reanchored after the stacked layout/fullscreen/input changes. Preserve stable Fast Forward action ID 1; do not merge the old checkpoint as-is. Codex ownership unchanged. Quit Game PR #40 is merged. Fast Forward still needs its own current-main PR, scope review and checks; existing checkpoint is preserved. Live gameplay speed, pacing, physical controls and audio remain unverified. Add a Fast Forward option to the Recomp Menu that cycles Off (1×) → 2× → 4× → Off (1×) and clearly displays the current mode. Use actual 1×, 2× and 4× gameplay speeds without changing existing binding or input settings. Verify the cycle and measured game speed, input responsiveness, frame pacing and audio behavior at each speed on Windows, Linux and macOS. Integration checkpoint [`5c897bc5`](https://github.com/Adeelshah001/bof1-Recomp/tree/codex/task-22-fast-forward-cycle) is packaged with the exact Quit Game patch. The synthetic keyboard cycle, repeat guard, and rendered digits passed on Linux x86-64, Intel macOS, and Apple Silicon. All three packages, Windows codegen, and updater checks passed. [Native CI](https://github.com/Adeelshah001/bof1-Recomp/actions/runs/47459869251) · [Package CI](https://github.com/Adeelshah001/bof1-Recomp/actions/runs/47459873134). Then sync to current main, confirm the diff contains only Task 22, and open the ready PR. Live gameplay speed, pacing, physical controls, and audio remain unverified. |
| 23 | Recomp Menu: display filter | active | 90 | — | Astra A | 5 | Local verified candidate: Off (default), Scanlines and Bilinear change only guest output. Live 4:3, widescreen, fullscreen, resize and relaunch passed with unchanged menu pixels, palettes, and saves. Scanlines intentionally have no visible effect at 1×. Staging follows #18 and shared menu integration; native Windows/macOS runtime not yet verified. Begin private scope on live Off and Scanlines with persisted preference. Evaluate bilinear separately only if it is safe and genuinely independent of the game palette and render layout. Add a live Display Filter option to the Recomp Menu: Off (default, pixel-sharp) and Scanlines. Evaluate bilinear smoothing as a separate option if feasible. Persist the selection and keep it separate from SNES Palette (#20); it must not change internal render resolution, game palette data or saves. Check representative 4:3, widescreen and fullscreen views, with text readability and before/after visuals on Windows, Linux and macOS. |
| 24 | Windows release: restore the executable icon | planned | 0 | — | Unassigned | 7 | The current Windows release reportedly shows a missing EXE icon. Find where the icon resource is lost, make the intended logo appear on BOF1R.exe and shortcuts, and check a freshly extracted published-style ZIP in Windows Explorer before and after setup. |
| 25 | Windows launcher: optional desktop shortcut after first install | planned | 0 | — | Unassigned | 7, 7.3, 24 | After successful first setup, offer to create a desktop shortcut to launch BOF1R. Make it opt-in, avoid duplicate shortcuts, use the proper icon and working directory, and make the shortcut start the compiled game without opening the installer. Verify paths with spaces and a redirected Windows Desktop. Declining does not affect the install. |
| 26 | Launcher: controller navigation | planned | 0 | — | Unassigned | 7, 7.1 | Support controller-only navigation in the interactive launcher, including Play, language and region selection, confirm/cancel, and setup prompts. Provide a controller-usable path for ROM selection where the native picker does not support it. Preserve keyboard and mouse input, show focus clearly, and test connect/disconnect, cancellation and common controller layouts on supported ports. |
| 27 | Widescreen: keep battle-entry transitions wide | active | 90 | — | Astra C | 4.5, 14 | Asset-free packaging and a real Linux matched comparison over 650 transition frames passed. A natural encounter and controlled native scripted paths stay wide without changing center pixels or guest state. Exact integration candidate is preserved locally; stage after shared registries from #50/#51 settle. No Windows/macOS native proof yet. Working on the transient 4:3 battle-entry regression; first verify whether prior widescreen fixes already cover it. With Widescreen enabled, the flash into battle briefly falls back to the original aspect ratio before going wide again. Find the underlying render-state handoff and keep the wide viewport active for every transition frame, including the flash and first battle frame, without altering the intended effect or stretching the center. With Widescreen off, preserve original framing. Verify frame-by-frame in a representative random encounter and scripted battle, and capture real before/after video. |

## Language expansion scope

- **8.1: Official language portability.** Map dialogue, menus, item and
  spell names, text controls, glyphs and text-bearing tiles from the USA,
  European and Japanese variants. Decouple language choice from the gameplay
  profile and saves. Keep the clean-ROM-only install requirement and confirm
  how cross-region assets can be provided without shipping raw ROM extracts.
- **8.2: New localization packs.** Confirm the speaker-count metric and
  language shortlist before implementation. Recreate the original game's
  visual style and behavior for translated dialogue, HUD and menus. Include
  matching glyphs and text-bearing tiles; support shaping, reading direction,
  and wrapping where needed. Require native-speaker review, live captures
  and checks for clipping, missing glyphs and untranslated screens. Ship
  only assets cleared for redistribution or generated locally.
- Technical reference: [Matthew Stanley, Decomps & Recomps in 2026](https://1379.tech/decompilation-vs-recompilation-wrong-questions/#going-beyond-the-rom).
  Evaluate its approach for BOF1R: verify the expected data per ROM revision,
  replace locale assets at runtime, and let the original game render them
  where feasible. Do not write to the player's input ROM.

## Backlog (unscheduled)

Task IDs are stable references, not release versions or scheduled dates.
For new backlog tasks, use the next free ID across the roadmap and backlog.

## Releases
- [v0.4.6](https://github.com/Adeelshah001/bof1-Recomp/releases/tag/v0.4.6) (latest stable; exact `7f4692d`): verified EU field/battle colors, two scoped Japanese battle palettes, regional recruitment and flea-market updates, more EU/JP cold-cache coverage, and one bundled Windows compiler. All three downloadable ZIPs verified against [the release checksums](https://github.com/Adeelshah001/bof1-Recomp/releases/download/v0.4.6/SHA256SUMS.txt); no later `main` work included.
- [v0.4.5](https://github.com/Adeelshah001/bof1-Recomp/releases/tag/v0.4.5): faster first-run compilation, Windows elapsed time and Cancel, controller remapping, updater fixes and Japanese profile coverage. All three public ZIPs verified.
- [v0.4.4](https://github.com/Adeelshah001/bof1-Recomp/releases/tag/v0.4.4) (stable): launcher codegen hotfix published. All platform assets match the release checksums, and the downloaded Windows ZIP contains the exact validated fix.
- [v0.4.3](https://github.com/Adeelshah001/bof1-Recomp/releases/tag/v0.4.3) (stable): Windows, Linux, and macOS packages published and checksum-verified. Includes Parts 1–3 installer/updater fixes and Muse’s merged Part 4 improvements. Gemini can use this release for playtesting.
- v0.1 — first public player package.
- v0.2 (2026-12-02) — widescreen battles incl. dark variants, Drogen
  pillarbox fix, overworld torn-strip fix, Victory stays widescreen,
  11 pre-compiled functions, hardened startup.
- v0.3 (2026-12-02) — auto-update, trimmed ~118 MB package, Gemini
  polish fixes.
- v0.3.5 (2026-12-02) — native mixer (full-speed pacing), 56D4 heal fix.
- [v0.4](https://github.com/Adeelshah001/bof1-Recomp/releases/tag/v0.4)
  (2026-12-03) — published from `ccff7db` with verified Windows, Linux and
  universal macOS ZIPs and checksums. Includes tasks 3.7, 3.8 and 4, Omni
  regional previews, the localized Recomp Menu, and XP fixes. The draft
  regional equipment-parity PR #5 is not included. No separate v0.3.7
  release was made.
- [v0.4.1](https://github.com/Adeelshah001/bof1-Recomp/releases/tag/v0.4.1)
  (2026-12-03) — ROM-only Omni ZIPs for Windows, Linux and universal macOS,
  with Improved 2.2 bundled for USA and independent regional previews for
  EU and JP. Also ships Muse's verified 4.2 feedback fixes. The draft
  regional equipment-parity PR #5 is not included.
- [v0.4.2](https://github.com/Adeelshah001/bof1-Recomp/releases/tag/v0.4.2)
  (2026-12-03) — Windows, Linux and universal macOS packages verified by
  release CI. Adds widescreen for 18 scripted battles and regional
  equipment, shop price, fusion AP, enemy balance and Gobi recruitment
  changes. EU/JP remain previews. Windows ZIP updated in place to fix the CMake resource compiler path (setup stopped at 66%); use a fresh extraction. Linux/macOS packages unchanged. Gemini's morning gameplay QA is pending.
- Release style: DWG2Recomp — a brief, simple bulleted changelog under
  a single ## Changelog heading, nothing else.

## Current technical state (headline facts)
- USA coverage FULLY_STATIC in the verified playtest: 0 interpreted instructions,
  0 ROM misses (incl. Quick Save path, verified 2026-12-03).
  EU/JP preview builds may use interpreter fallback.
- Sound: BOF-specific native mixer (src/native_mixer.h), byte-exact vs
  the interpreted mixer; kill switch GBARECOMP_BOF1R_NATIVE_MIXER.
  The framework's mp2k_native_mix does NOT fit this driver — do not
  retry it (evidence in PROJECT_MEMORY.md).
- Battles: 108 authored wide looks + dark variants wired via
  (MAP_ID, script byte) + centre-hash proof; mirror fallback; kill
  switch GBARECOMP_BOF1R_BATTLE_AUTHORED=0.
- Field: 284-wide view with authored margins; scroll flash fixed in 3.7;
  frontier columns past the streamed edge handled by a read-only
  tilemap provider (3.8, field_view.h); kill switch
  GBARECOMP_BOF1R_FIELD_FRONTIER=0.
- Mixer IWRAM code cannot be healed/baked (runtime-patched slots);
  do NOT declare 0x030054B0 in game.toml and do NOT enable
  GBARECOMP_RAM_OVERLAY_HEAL.

## Known open
- Trimmed package's edited start_bof1r_recomp.ps1 portable branches
  never ran on real PowerShell — wants one user-side Windows run when
  the next release is cut.
- ROM-only is a release requirement for all three platforms. Release CI
  verifies each ZIP includes the exact credited Improved 2.2 USA patch.
  EU and JP use their own built-in regional preparation, not the USA IPS.
- Gemini playtest on the latest published release: controller/audio, updates,
  and regional save/reload. Existing staged feedback remains with Muse (4.2).

## Standing rules (short form — full text in PROJECT_MEMORY.md)
- Omni is the persistent entry point; git work on local disk only (Drive
  sync serves stale git). Never delete anything without Adeel's explicit
  permission. Shared notes are in agent-docs.
- Follow the all-agent Ponytail full and multi-agent requirements above.
- Save states allowed for TESTING only; shipped game has them removed.
- HD-upscale mod: decided against (2026-11-09), do not re-propose.

## Agents
Every milestone has a named owner (see the table). Owners keep their
own rows current; Dots coordinates across owners.
- Dots — repo management + coordination of this board; launcher rework
  (PR #1 "dot/rom-only-launcher" merged 2026-12-03); Recomp Menu build.
- Muse — fixes and smaller implementations; watches Drive and the board;
  maintains the dashboard and verifies/fixes packages it claims.
- Gemini — routine published-release QA and playtesting; at each chime
  three parallel regional subagents post one package each for Dots or Muse
  to claim under the queue rules.
- Codex — framework + launcher groundwork (historical).
