# BOF1R — Shared Board (all agents)

The one board every agent working in this repo reads and updates.
Muse's live dashboard mirrors this data for the user.

## Update rules
- Whoever starts, finishes, blocks, or pauses work updates this board in
  the SAME push as that work. No separate board-only commits needed.
- Progress moves in 10% steps (0/10/20...100), simple integers.
- Statuses: complete / active / paused / planned / blocked.
- Never renumber build IDs. Intermediate builds insert by decimal ID
  (e.g. 3.7 sits between 3 and 4) without moving anything else.
- Release version is a separate field; a build is complete when its work
  is on main and verified, not when a release is tagged.
- Unscheduled work stays in Backlog until the user assigns it an ID.

## Board — 2026-12-03 00:21 EST

| ID | Milestone | Status | % | Version | Owner | Notes |
|----|-----------|--------|---|---------|-------|-------|
| 1 | Gemini polish fixes | complete | 100 | v0.3 | Muse | Shipped in v0.3 |
| 2 | Auto-update + trimmed package | complete | 100 | v0.3 | Muse | Shipped in v0.3 |
| 3 | Native mixer hook | complete | 100 | v0.3.5 | Muse | BOF-specific mixer, byte-exact A/B |
| 3.7 | v0.3.5 feedback fixes | complete | 100 | v0.3.7 | Muse | On main (7d2f7ac); 0 misses, FULLY_STATIC; v0.3.7 tag pending (user's step). Known open: Drogen grass sliver + Camlan bar need a framework per-column mask |
| 4 | Widescreen title screen + in-game menus | paused | 10 | v0.4 | Muse | Paused until 3.7 done — condition met 2026-12-03, resumes on the user's go |
| 5 | Recomp Menu | active | 10 | — | Dots | Building from agent-docs/RECOMP_MENU_SPEC.md; framework first pass in RECOMP_MENU.md; UI/HUD extraction not yet done |
| 6 | Mac port | planned | 0 | — | — | Windows/Linux/Mac packages together from then on |
| 7 | Omni launcher | planned | 0 | — | — | Every official language release, all 3 ports |
| 8 | Language extraction + implementation pipeline | planned | 0 | — | — | |

## Backlog (unscheduled)
- Widescreen scripted-only battle scenes: wire the 23 scripted-only
  scenes (looks 85..107) via their 54 scripted call sites. No ID yet.

## Agents
- Muse — builds, verification, releases support; dashboard upkeep.
- Dots — repo management; launcher rework (PR #1 merged 2026-12-03);
  Recomp Menu (in progress).
- Gemini — real-Windows playtesting (finds the bugs the rig can't).
- Codex — framework + launcher groundwork (historical).
